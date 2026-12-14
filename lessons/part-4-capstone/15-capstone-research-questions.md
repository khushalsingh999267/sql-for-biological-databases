# Lesson 15: Capstone, answering real research questions

> Part 4, Capstone · Time: 60+ min · Previous: [Lesson 14](../part-3-building-databases/14-indexes-views-and-performance.md) · Back to [course overview](../../README.md)

## 1. How to use this lesson

These are questions I've actually been asked, more or less. Write your own query first, then open the solution. Each one lists the lessons it draws on in case you get stuck.

---

## 2. Build a "gene card"

*A clinician asks: "Tell me everything we have on CFTR." Produce one row with its ID, name, location, aliases, previous symbols, gene groups, UniProt accession(s) and curated variants.*

Uses: joins (05), subqueries (08), `GROUP_CONCAT` (04).

<details>
<summary>Solution</summary>

```sql
SELECT g.hgnc_id,
       g.symbol,
       g.name,
       g.location,
       (SELECT GROUP_CONCAT(alias_symbol, ', ')
          FROM gene_aliases WHERE hgnc_id = g.hgnc_id)               AS aliases,
       (SELECT GROUP_CONCAT(previous_symbol, ', ')
          FROM gene_previous_symbols WHERE hgnc_id = g.hgnc_id)      AS previous_symbols,
       (SELECT GROUP_CONCAT(gg.group_name, '; ')
          FROM gene_group_members AS m
          JOIN gene_groups AS gg ON m.group_id = gg.group_id
         WHERE m.hgnc_id = g.hgnc_id)                                AS gene_groups,
       (SELECT GROUP_CONCAT(uniprot_id, ', ')
          FROM gene_proteins WHERE hgnc_id = g.hgnc_id)              AS uniprot,
       (SELECT GROUP_CONCAT(legacy_name || ' (' || rsid || ')', ', ')
          FROM clinical_variants WHERE hgnc_id = g.hgnc_id)          AS curated_variants
FROM genes AS g
WHERE g.symbol = 'CFTR';
```

<!-- result -->
Output:

| hgnc_id | symbol | name | location | aliases | previous_symbols | gene_groups | uniprot | curated_variants |
|---|---|---|---|---|---|---|---|---|
| HGNC:1884 | CFTR | CF transmembrane conductance regulator | 7q31.2 | ABC35, CFTR/MRP, MRP7, TNR-CFTR, dJ760C5.1 | ABCC7, CF | Chloride channels, ATP-gated CFTR; ATP binding cassette subfamily C | P13569 | F508del (rs113993960), G551D (rs75527207) |

*1 row.*
<!-- /result -->

Each scalar subquery collapses a one-to-many table into a single text cell. Doing this with plain joins would multiply rows (aliases x groups x variants).

</details>

---

## 3. Clean a gene list from an old paper

*You've been handed this list: `p53, HER2, MLL, GBA, SEPT7, CAP, KRAS, FOO1`. Map every entry to its current approved symbol, say how it matched, and flag entries that are ambiguous (match more than one gene).*

Uses: CTEs (08), `UNION ALL` (11), window functions (10), `CASE` (07).

<details>
<summary>Solution</summary>

```sql
WITH input(query) AS (
    VALUES ('p53'), ('HER2'), ('MLL'), ('GBA'), ('SEPT7'), ('CAP'), ('KRAS'), ('FOO1')
),
matches AS (
    SELECT i.query, g.symbol, 1 AS priority, 'approved' AS matched_as
    FROM input AS i JOIN genes AS g ON g.symbol = i.query
    UNION ALL
    SELECT i.query, g.symbol, 2, 'previous symbol'
    FROM input AS i
    JOIN gene_previous_symbols AS p ON p.previous_symbol = i.query
    JOIN genes AS g ON g.hgnc_id = p.hgnc_id
    UNION ALL
    SELECT i.query, g.symbol, 3, 'alias'
    FROM input AS i
    JOIN gene_aliases AS a ON a.alias_symbol = i.query
    JOIN genes AS g ON g.hgnc_id = a.hgnc_id
),
best AS (                        -- keep only the best kind of match per query
    SELECT *, MIN(priority) OVER (PARTITION BY query) AS best_priority
    FROM matches
)
SELECT i.query,
       CASE
           WHEN COUNT(b.symbol) = 0 THEN 'NOT FOUND'
           WHEN COUNT(b.symbol) > 1 THEN 'AMBIGUOUS'
           ELSE 'ok'
       END                                   AS status,
       GROUP_CONCAT(b.symbol, ', ')          AS current_symbol,
       MAX(b.matched_as)                     AS matched_as
FROM input AS i
LEFT JOIN best AS b ON b.query = i.query AND b.priority = b.best_priority
GROUP BY i.query
ORDER BY status DESC, i.query;
```

<!-- result -->
Output:

| query | status | current_symbol | matched_as |
|---|---|---|---|
| GBA | ok | GBA1 | previous symbol |
| HER2 | ok | ERBB2 | alias |
| KRAS | ok | KRAS | approved |
| MLL | ok | KMT2A | previous symbol |
| SEPT7 | ok | SEPTIN7 | previous symbol |
| p53 | ok | TP53 | alias |
| FOO1 | NOT FOUND | NULL | NULL |
| CAP | AMBIGUOUS | BRD4, CAP1, HACD1, LNPEP, SERPINB6, SORBS1 | alias |

*8 rows.*
<!-- /result -->

`p53` is not an approved symbol (approved symbols are upper case and `=` is case-sensitive), but HGNC lists `p53` as an alias of `TP53`, so it still resolves. `HER2` resolves the same way to `ERBB2`. `CAP` is a real-world trap: it's an alias for several unrelated genes. Never resolve such symbols automatically.

</details>

---

## 4. Genome census table

*For a paper's Table 1: for every chromosome in natural order, the number of protein-coding genes, non-coding RNA genes and pseudogenes, plus the percentage that are protein-coding.*

Uses: joins (05), `CASE` pivot (07), aggregates (04).

<details>
<summary>Solution</summary>

```sql
SELECT c.chromosome,
       SUM(lt.locus_group = 'protein-coding gene')  AS protein_coding,
       SUM(lt.locus_group = 'non-coding RNA')       AS ncrna,
       SUM(lt.locus_group = 'pseudogene')           AS pseudogenes,
       COUNT(*)                                     AS all_loci,
       ROUND(100.0 * SUM(lt.locus_group = 'protein-coding gene') / COUNT(*), 1) AS pct_coding
FROM chromosomes AS c
JOIN genes       AS g  ON g.chromosome    = c.chromosome
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
GROUP BY c.chromosome
ORDER BY c.sort_order;
```

<!-- result -->
Output:

| chromosome | protein_coding | ncrna | pseudogenes | all_loci | pct_coding |
|---|---|---|---|---|---|
| 1 | 2003 | 995 | 1261 | 4301 | 46.6 |
| 2 | 1212 | 635 | 1121 | 3065 | 39.5 |
| 3 | 1035 | 556 | 967 | 2585 | 40.0 |
| 4 | 741 | 582 | 692 | 2025 | 36.6 |
| 5 | 814 | 708 | 667 | 2263 | 36.0 |
| 6 | 1008 | 849 | 834 | 2723 | 37.0 |
| 7 | 891 | 452 | 774 | 2242 | 39.7 |
| 8 | 681 | 386 | 571 | 1661 | 41.0 |
| 9 | 748 | 326 | 646 | 1743 | 42.9 |
| 10 | 714 | 389 | 625 | 1747 | 40.9 |

*25 rows; first 10 shown.*
<!-- /result -->

Shortcut: in SQLite a comparison returns 1 or 0, so `SUM(condition)` counts matching rows. (In PostgreSQL write `COUNT(*) FILTER (WHERE condition)` or the `CASE` form from Lesson 07.)

</details>

---

## 5. Which gene families are most spread across the genome?

*Some families sit in one cluster (like the HOX clusters); others are scattered. For gene groups with at least 20 members, rank them by how many different chromosomes their members are on.*

Uses: joins (05), `COUNT(DISTINCT)` and `HAVING` (04), window ranking (10).

<details>
<summary>Solution</summary>

```sql
SELECT gg.group_name,
       COUNT(*)                     AS members,
       COUNT(DISTINCT g.chromosome) AS chromosomes,
       RANK() OVER (ORDER BY COUNT(DISTINCT g.chromosome) DESC) AS spread_rank
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
JOIN genes              AS g ON m.hgnc_id   = g.hgnc_id
GROUP BY gg.group_id, gg.group_name
HAVING COUNT(*) >= 20
ORDER BY spread_rank, members DESC
LIMIT 10;
```

<!-- result -->
Output:

| group_name | members | chromosomes | spread_rank |
|---|---|---|---|
| Long non-coding RNAs with non-systematic symbols | 540 | 25 | 1 |
| Antisense RNAs | 3182 | 24 | 2 |
| Long independently transcribed non-coding RNAs | 2397 | 24 | 2 |
| MicroRNAs | 1465 | 24 | 2 |
| Zinc fingers C2H2-type | 784 | 24 | 2 |
| Divergent transcripts | 778 | 24 | 2 |
| WD repeat domain containing | 271 | 24 | 2 |
| Armadillo like helical domain containing | 244 | 24 | 2 |
| RNA binding motif containing | 213 | 24 | 2 |
| Tetratricopeptide repeat domain containing | 114 | 24 | 2 |

*10 rows.*
<!-- /result -->

And the most *clustered* families, all members on a single chromosome:

```sql
SELECT gg.group_name, COUNT(*) AS members, MIN(g.chromosome) AS chromosome
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
JOIN genes              AS g ON m.hgnc_id   = g.hgnc_id
GROUP BY gg.group_id, gg.group_name
HAVING COUNT(*) >= 20 AND COUNT(DISTINCT g.chromosome) = 1
ORDER BY members DESC
LIMIT 10;
```

<!-- result -->
Output:

| group_name | members | chromosome |
|---|---|---|
| Immunoglobulin heavy locus at 14q32.33 | 188 | 14 |
| T cell receptor alpha locus at 14q11.2 | 117 | 14 |
| Immunoglobulin lambda locus at 22q11.2 | 89 | 22 |
| T cell receptor beta locus at 7q34 | 87 | 7 |
| Immunoglobulin kappa locus at 2p11.2 | 83 | 2 |
| Clustered protocadherins | 64 | 5 |
| Olfactory receptors, family 52 | 49 | 11 |
| Olfactory receptors, family 51 | 44 | 11 |
| Histocompatibility complex | 44 | 6 |
| MicroRNA MIR515 family | 42 | 19 |

*10 rows.*
<!-- /result -->

</details>

---

## 6. A pharmacogenomics panel

*List every drug-response variant with its gene, location, the gene's EC enzyme number(s) if any, and how many other curated variants that gene has.*

Uses: joins and `LEFT JOIN` (05), `GROUP_CONCAT` (04), window functions (10).

<details>
<summary>Solution</summary>

```sql
SELECT v.rsid,
       g.symbol,
       g.location,
       v.legacy_name,
       v.condition,
       COALESCE(GROUP_CONCAT(e.ec_number, ', '), '-')  AS ec_numbers
FROM clinical_variants AS v
JOIN genes             AS g ON v.hgnc_id = g.hgnc_id
LEFT JOIN gene_enzymes AS e ON g.hgnc_id = e.hgnc_id
WHERE v.clinical_significance = 'drug response'
GROUP BY v.variant_id
ORDER BY g.symbol, v.rsid;
```

<!-- result -->
Output:

| rsid | symbol | location | legacy_name | condition | ec_numbers |
|---|---|---|---|---|---|
| rs671 | ALDH2 | 12q24.12 | ALDH2*2 (E487K) | Alcohol flushing reaction | 1.2.1.3 |
| rs4244285 | CYP2C19 | 10q23.33 | CYP2C19*2 | Clopidogrel response | 1.14.14.51 |
| rs1057910 | CYP2C9 | 10q23.33 | CYP2C9*3 | Warfarin dose requirement | 1.14.14.51 |
| rs1799853 | CYP2C9 | 10q23.33 | CYP2C9*2 | Warfarin dose requirement | 1.14.14.51 |
| rs3892097 | CYP2D6 | 22q13.2 | CYP2D6*4 | Codeine and tamoxifen metabolism | 1.14.14.1 |
| rs4149056 | SLCO1B1 | 12p12.1 | SLCO1B1*5 | Simvastatin-induced myopathy | - |
| rs9923231 | VKORC1 | 16p11.2 | VKORC1 -1639G>A | Warfarin dose requirement | - |

*7 rows.*
<!-- /result -->

Then, keeping every row, add the per-gene variant count with a window:

```sql
SELECT g.symbol,
       v.rsid,
       v.legacy_name,
       COUNT(*) OVER (PARTITION BY g.symbol) AS variants_in_gene
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id
WHERE v.clinical_significance = 'drug response'
ORDER BY variants_in_gene DESC, g.symbol;
```

<!-- result -->
Output:

| symbol | rsid | legacy_name | variants_in_gene |
|---|---|---|---|
| CYP2C9 | rs1799853 | CYP2C9*2 | 2 |
| CYP2C9 | rs1057910 | CYP2C9*3 | 2 |
| ALDH2 | rs671 | ALDH2*2 (E487K) | 1 |
| CYP2C19 | rs4244285 | CYP2C19*2 | 1 |
| CYP2D6 | rs3892097 | CYP2D6*4 | 1 |
| SLCO1B1 | rs4149056 | SLCO1B1*5 | 1 |
| VKORC1 | rs9923231 | VKORC1 -1639G>A | 1 |

*7 rows.*
<!-- /result -->

</details>

---

## 7. Which genes have been renamed the most?

*Gene names change as biology is understood better, which breaks old analyses. Find the genes with the most previous symbols, and show those symbols.*

Uses: joins (05), aggregation (04).

<details>
<summary>Solution</summary>

```sql
SELECT g.symbol,
       g.name,
       COUNT(*) AS n_previous,
       GROUP_CONCAT(p.previous_symbol, ', ') AS previous_symbols
FROM genes AS g
JOIN gene_previous_symbols AS p ON g.hgnc_id = p.hgnc_id
GROUP BY g.hgnc_id, g.symbol, g.name
ORDER BY n_previous DESC, g.symbol
LIMIT 10;
```

<!-- result -->
Output:

| symbol | name | n_previous | previous_symbols |
|---|---|---|---|
| OR4H6P | olfactory receptor family 4 subfamily H member 6 pseudogene | 18 | OR4H10, OR4H10P, OR4H11, OR4H11P, OR4H1P, OR4H2, OR4H2P, OR4H3, OR4H3P, OR4H4, OR4H4P, OR4H5, OR4H5P, OR4H7, OR4H7P, OR4H8, OR4H8P, OR4H9P |
| ARX | aristaless related homeobox | 11 | MRX29, MRX32, MRX33, MRX36, MRX38, MRX43, MRX54, MRX76, MRX87, MRXS1, PRTS |
| OR5B1P | olfactory receptor family 5 subfamily B member 1 pseudogene | 11 | OR5B14P, OR5B5, OR5B5P, OR5B6, OR5B6P, OR5B7, OR5B7P, OR5B8, OR5B8P, OR5B9, OR5B9P |
| OR5D2P | olfactory receptor family 5 subfamily D member 2 pseudogene | 11 | OR5D10P, OR5D11, OR5D11P, OR5D12, OR5D12P, OR5D1P, OR5D5P, OR5D6P, OR5D7P, OR5D8P, OR5D9P |
| CD59 | CD59 molecule (CD59 blood group) | 8 | HRF20, MACIF, MIC11, MIN1, MIN2, MIN3, MIRL, MSK21 |
| CTSLP2 | cathepsin L pseudogene 2 | 8 | CTSL1P2, CTSL1P5, CTSL1P7, CTSLL2, CTSLL5, CTSLL7, CTSLP5, CTSLP7 |
| FOXG1 | forkhead box G1 | 8 | FKH2, FKHL1, FKHL2, FKHL3, FKHL4, FOXG1A, FOXG1B, FOXG1C |
| FRMPD2B | FERM and PDZ domain containing 2B (pseudogene) | 8 | FRMPD2L1, FRMPD2L2, FRMPD2P1, FRMPD2P2, PDZD5A, PDZD5B, PDZK5A, PDZK5B |
| OR1F1 | olfactory receptor family 1 subfamily F member 1 | 8 | OR1F10, OR1F13P, OR1F4, OR1F5, OR1F6, OR1F7, OR1F8, OR1F9 |
| POLR1HASP | POLR1H antisense, pseudogene | 7 | C6orf12, HCG8, NCRNA00171, ZNRD1-AS, ZNRD1-AS1, ZNRD1AS, ZNRD1ASP |

*10 rows.*
<!-- /result -->

</details>

---

## 8. Find enzymes that do the same job as CYP2C9

*CYP2C9 metabolises warfarin. Which other human genes share at least one EC number with it?*

Uses: self-join (05), subqueries (08).

<details>
<summary>Solution</summary>

A self-join joins a table to itself, here `gene_enzymes` (as `e1` for CYP2C9) to `gene_enzymes` (as `e2` for everyone else):

```sql
SELECT e1.ec_number,
       g2.symbol,
       g2.name
FROM genes AS g1
JOIN gene_enzymes AS e1 ON g1.hgnc_id    = e1.hgnc_id
JOIN gene_enzymes AS e2 ON e1.ec_number  = e2.ec_number
JOIN genes        AS g2 ON e2.hgnc_id    = g2.hgnc_id
WHERE g1.symbol = 'CYP2C9'
  AND g2.symbol <> 'CYP2C9'
ORDER BY e1.ec_number, g2.symbol;
```

<!-- result -->
Output:

| ec_number | symbol | name |
|---|---|---|
| 1.14.14.51 | CYP2C19 | cytochrome P450 family 2 subfamily C member 19 |

*1 row.*
<!-- /result -->

</details>

---

## 9. A data-quality audit

*Before trusting a database, audit it. Produce one table reporting: protein-coding genes with no UniProt ID, protein-coding genes with no MANE Select transcript, genes with no chromosome, aliases that are also another gene's approved symbol, and curated variants with no protein change.*

Uses: everything: anti-joins (05), `NOT EXISTS` (08), `UNION ALL` and `INTERSECT` (11).

<details>
<summary>Solution</summary>

```sql
WITH coding AS (
    SELECT g.*
    FROM genes AS g
    JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
    WHERE lt.locus_group = 'protein-coding gene'
)
SELECT 'protein-coding genes without UniProt' AS check_name,
       COUNT(*) AS n
FROM coding AS c
WHERE NOT EXISTS (SELECT 1 FROM gene_proteins AS p WHERE p.hgnc_id = c.hgnc_id)

UNION ALL
SELECT 'protein-coding genes without MANE Select', COUNT(*)
FROM coding WHERE mane_select_ensembl IS NULL

UNION ALL
SELECT 'genes without a chromosome', COUNT(*)
FROM genes WHERE chromosome IS NULL

UNION ALL
SELECT 'aliases that clash with an approved symbol', COUNT(*)
FROM (SELECT alias_symbol FROM gene_aliases INTERSECT SELECT symbol FROM genes)

UNION ALL
SELECT 'curated variants without protein change', COUNT(*)
FROM clinical_variants WHERE protein_change IS NULL;
```

<!-- result -->
Output:

| check_name | n |
|---|---|
| protein-coding genes without UniProt | 19 |
| protein-coding genes without MANE Select | 120 |
| genes without a chromosome | 36 |
| aliases that clash with an approved symbol | 477 |
| curated variants without protein change | 5 |

*5 rows.*
<!-- /result -->

</details>

---

## 10. Where to go next

That's the course. Three things I'd do next:

1. Query a bigger database. The [UCSC Genome Browser](https://genome.ucsc.edu/goldenPath/help/mysql.html) and [Ensembl](https://www.ensembl.org/info/data/mysql.html) both run public MySQL servers, and [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) publishes downloads you can load yourself. Everything in this course works there, with small dialect differences.
2. Run SQL from code. Python ships with `sqlite3`, pandas has `read_sql`, and R has `DBI` with `RSQLite`. [DuckDB](https://duckdb.org/) can query large CSV and Parquet files directly, which is handy for count matrices.
3. Model your own data. Pick a dataset from your lab and design tables for it with the checklist in [Lesson 12](../part-3-building-databases/12-create-tables-and-constraints.md). This is where it starts to stick.
