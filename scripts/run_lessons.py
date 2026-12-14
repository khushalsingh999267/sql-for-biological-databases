#!/usr/bin/env python3
"""Run every SQL example in the lessons against data/biodb.sqlite.

    python scripts/run_lessons.py            # check: every query runs, results are current
    python scripts/run_lessons.py --update   # re-run queries and rewrite the result tables

How code blocks are treated (the word after ```sql):
    ```sql          run it and show its result table underneath
    ```sql silent   run it but show no result (setup statements)
    ```sql error    it is SUPPOSED to fail; the error message is shown
    ```sql norun    never run (syntax templates, pseudo-code)

Each lesson file runs against its own fresh in-memory copy of the database,
so lessons that change data (INSERT, UPDATE, DELETE ...) never touch the
real file and never affect each other.
"""
from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "biodb.sqlite"
LESSONS = ROOT / "lessons"
MAX_ROWS = 10

BLOCK = re.compile(
    r"(?P<indent>[ \t]*)```sql(?P<flags>[^\n]*)\n(?P<code>.*?)\n(?P=indent)```"
    r"(?P<result>\n\n(?P=indent)<!-- result -->\n.*?<!-- /result -->)?",
    re.S,
)


def fresh_db() -> sqlite3.Connection:
    disk = sqlite3.connect(DB_PATH)
    mem = sqlite3.connect(":memory:", isolation_level=None)  # autocommit, so lessons can use BEGIN/COMMIT
    disk.backup(mem)
    disk.close()
    mem.execute("PRAGMA foreign_keys = ON")
    return mem


def statements(sql: str) -> list[str]:
    out, buf = [], ""
    for line in sql.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            out.append(buf.strip())
            buf = ""
    if buf.strip() and not all(
        l.strip().startswith("--") or not l.strip() for l in buf.splitlines()
    ):
        out.append(buf.strip())
    return out


def run_block(con: sqlite3.Connection, sql: str):
    """Return (columns, rows) of the last statement that produced rows."""
    cols, rows = None, None
    for stmt in statements(sql):
        cur = con.execute(stmt)
        if cur.description:
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            if stmt.upper().lstrip().startswith("EXPLAIN QUERY PLAN"):
                # the id/parent columns vary between SQLite versions; keep the readable part
                i = cols.index("detail")
                cols, rows = ["detail"], [(r[i],) for r in rows]
    return cols, rows


def fmt(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, float):
        v = round(v, 2)
    text = " ".join(str(v).split()) if "\n" in str(v) else str(v)  # keep tables on one line
    return text.replace("|", "\\|")


def render(cols, rows, indent: str) -> str:
    if cols is None:
        body = "*Statement ran successfully (it returns no rows).*"
    elif not rows:
        body = "*(no rows)*"
    else:
        lines = [
            "| " + " | ".join(cols) + " |",
            "|" + "|".join("---" for _ in cols) + "|",
        ]
        lines += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows[:MAX_ROWS]]
        note = (
            f"*{len(rows):,} rows; first {MAX_ROWS} shown.*"
            if len(rows) > MAX_ROWS
            else f"*{len(rows)} row{'s' if len(rows) != 1 else ''}.*"
        )
        body = "\n".join(lines) + "\n\n" + note
    body = "\n".join((indent + l) if l else l for l in body.splitlines())
    return f"\n\n{indent}<!-- result -->\n{indent}Output:\n\n{body}\n{indent}<!-- /result -->"


def process(path: Path, update: bool) -> list[str]:
    text = path.read_text(encoding="utf-8")
    con = fresh_db()
    problems: list[str] = []
    rel = path.relative_to(ROOT)

    def replace(m: re.Match) -> str:
        flags = m.group("flags").split()
        indent, code = m.group("indent"), m.group("code")
        block = m.group(0)[: len(m.group(0)) - len(m.group("result") or "")]
        line = text[: m.start()].count("\n") + 1
        if "norun" in flags:
            return m.group(0)
        try:
            cols, rows = run_block(con, code)
            if "error" in flags:
                problems.append(f"{rel}:{line}: expected an error but query succeeded")
                return m.group(0)
            if "silent" in flags:
                return block
            new = block + render(cols, rows, indent)
        except sqlite3.Error as e:
            if "error" not in flags:
                problems.append(f"{rel}:{line}: {e}")
                return m.group(0)
            msg = f"{indent}Output: this fails with `Error: {e}`"
            new = block + f"\n\n{indent}<!-- result -->\n{msg}\n{indent}<!-- /result -->"
        if not update and new != m.group(0):
            problems.append(f"{rel}:{line}: result table is out of date (run with --update)")
        return new

    new_text = BLOCK.sub(replace, text)
    if update and new_text != text:
        path.write_text(new_text, encoding="utf-8")
        print(f"updated {rel}")
    con.close()
    return problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true", help="rewrite result tables")
    ap.add_argument("files", nargs="*", type=Path)
    args = ap.parse_args()

    files = [f.resolve() for f in args.files] or sorted(LESSONS.rglob("*.md"))
    problems = [p for f in files for p in process(f, args.update)]
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(f"OK: all SQL in {len(files)} lesson files ran as expected.")


if __name__ == "__main__":
    main()
