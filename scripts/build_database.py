#!/usr/bin/env python3
"""Build the teaching database `data/biodb.sqlite` from public sources.

Sources
-------
1. HGNC complete set (HUGO Gene Nomenclature Committee) - every approved
   human gene symbol, its name, type, cytogenetic location and links to
   other databases. Freely available, no restrictions on use.
   https://www.genenames.org/download/archive/
2. data/curated/clinical_variants.csv - a small, hand-curated list of
   famous human variants (sickle cell, CFTR F508del, BRAF V600E ...),
   written for teaching. Always check real clinical facts in ClinVar/dbSNP.

Usage
-----
    python scripts/build_database.py              # download HGNC, then build
    python scripts/build_database.py --hgnc FILE  # use an HGNC file you already have

Only the Python standard library is needed.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sqlite3
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HGNC_URL = (
    "https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/"
    "hgnc_complete_set.txt"
)
RAW_HGNC = ROOT / "data" / "raw" / "hgnc_complete_set.txt"
VARIANTS_CSV = ROOT / "data" / "curated" / "clinical_variants.csv"
SCHEMA_SQL = ROOT / "data" / "schema.sql"
DB_PATH = ROOT / "data" / "biodb.sqlite"

CHROMOSOMES = [str(i) for i in range(1, 23)] + ["X", "Y", "MT"]


def download_hgnc(dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading HGNC complete set -> {dest}")
    urllib.request.urlretrieve(HGNC_URL, dest)


def split(value: str) -> list[str]:
    """HGNC packs multiple values into one cell separated by '|'."""
    return [v.strip() for v in value.split("|") if v.strip()]


def parse_chromosome(location: str) -> str | None:
    """'17q21.31' -> '17', 'Xp22.33' -> 'X', 'mitochondria' -> 'MT'."""
    if location == "mitochondria":
        return "MT"
    m = re.match(r"^(\d{1,2}|X|Y)(?=[pq]|cen| |$)", location)
    if m and m.group(1) in CHROMOSOMES:
        return m.group(1)
    return None


def build(hgnc_file: Path) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA_SQL.read_text())

    # --- chromosomes -------------------------------------------------------
    for order, chrom in enumerate(CHROMOSOMES, start=1):
        kind = (
            "mitochondrial" if chrom == "MT"
            else "sex" if chrom in ("X", "Y")
            else "autosome"
        )
        con.execute(
            "INSERT INTO chromosomes (chromosome, sort_order, chromosome_type) "
            "VALUES (?, ?, ?)",
            (chrom, order, kind),
        )

    # --- genes and friends -------------------------------------------------
    with hgnc_file.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter="\t"))

    locus_type_ids: dict[str, int] = {}
    groups: dict[int, str] = {}
    memberships: list[tuple[str, int]] = []  # inserted after gene_groups
    for r in rows:
        lt = r["locus_type"]
        if lt not in locus_type_ids:
            cur = con.execute(
                "INSERT INTO locus_types (locus_type, locus_group) VALUES (?, ?)",
                (lt, r["locus_group"]),
            )
            locus_type_ids[lt] = cur.lastrowid

        mane = split(r.get("mane_select", ""))
        mane_ensembl = next((m for m in mane if m.startswith("ENST")), None)
        mane_refseq = next((m for m in mane if m.startswith("NM_")), None)
        refseq = split(r["refseq_accession"])

        con.execute(
            """INSERT INTO genes (hgnc_id, symbol, name, locus_type_id,
                   chromosome, location, entrez_id, ensembl_gene_id,
                   refseq_accession, mane_select_ensembl, mane_select_refseq,
                   date_approved, date_modified)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                r["hgnc_id"], r["symbol"], r["name"], locus_type_ids[lt],
                parse_chromosome(r["location"]), r["location"] or None,
                int(r["entrez_id"]) if r["entrez_id"] else None,
                r["ensembl_gene_id"] or None,
                refseq[0] if refseq else None,
                mane_ensembl, mane_refseq,
                r["date_approved_reserved"] or None,
                r["date_modified"] or None,
            ),
        )

        for alias in sorted(set(split(r["alias_symbol"]))):
            con.execute("INSERT INTO gene_aliases VALUES (?, ?)", (r["hgnc_id"], alias))
        for prev in sorted(set(split(r["prev_symbol"]))):
            con.execute(
                "INSERT INTO gene_previous_symbols VALUES (?, ?)", (r["hgnc_id"], prev)
            )
        for acc in sorted(set(split(r["uniprot_ids"]))):
            con.execute("INSERT INTO gene_proteins VALUES (?, ?)", (r["hgnc_id"], acc))
        for ec in sorted(set(split(r["enzyme_id"]))):
            con.execute("INSERT INTO gene_enzymes VALUES (?, ?)", (r["hgnc_id"], ec))

        ids, names = split(r["gene_group_id"]), split(r["gene_group"])
        for gid, gname in zip(ids, names):
            groups.setdefault(int(gid), gname)
        for gid in sorted(set(int(g) for g in ids)):
            memberships.append((r["hgnc_id"], gid))

    con.executemany(
        "INSERT INTO gene_groups (group_id, group_name) VALUES (?, ?)",
        sorted(groups.items()),
    )
    con.executemany("INSERT INTO gene_group_members VALUES (?, ?)", memberships)

    # --- curated clinical variants ----------------------------------------
    with VARIANTS_CSV.open(newline="", encoding="utf-8") as fh:
        for v in csv.DictReader(fh):
            hit = con.execute(
                "SELECT hgnc_id FROM genes WHERE symbol = ?", (v["gene_symbol"],)
            ).fetchone()
            if hit is None:
                sys.exit(f"Variant {v['rsid']}: gene {v['gene_symbol']} not in HGNC")
            con.execute(
                """INSERT INTO clinical_variants (rsid, hgnc_id, protein_change,
                       legacy_name, consequence, clinical_significance,
                       condition, origin)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    v["rsid"], hit[0], v["protein_change"] or None,
                    v["legacy_name"], v["consequence"],
                    v["clinical_significance"], v["condition"], v["origin"],
                ),
            )

    # --- metadata ----------------------------------------------------------
    con.executemany(
        "INSERT INTO db_info (key, value) VALUES (?, ?)",
        [
            ("source", "HGNC complete set + curated clinical_variants.csv"),
            ("source_url", HGNC_URL),
            ("built_on", dt.date.today().isoformat()),
            ("gene_count", str(len(rows))),
        ],
    )
    con.commit()
    con.execute("VACUUM")
    con.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hgnc", type=Path, help="path to hgnc_complete_set.txt")
    args = ap.parse_args()

    hgnc = args.hgnc or RAW_HGNC
    if not hgnc.exists():
        download_hgnc(hgnc)
    build(hgnc)

    con = sqlite3.connect(DB_PATH)
    print(f"Built {DB_PATH.relative_to(ROOT)}")
    for (table,) in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ):
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<24}{n:>8,} rows")


if __name__ == "__main__":
    main()
