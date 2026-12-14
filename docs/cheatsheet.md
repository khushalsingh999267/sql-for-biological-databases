# SQL cheatsheet for biologists

Everything from the course on one page. Examples use `data/biodb.sqlite`.

## 1. Query skeleton (written order → run order)

```sql
SELECT    columns, aggregates        -- 5  what to show
FROM      table AS t                 -- 1  where the data lives
JOIN      other AS o ON t.k = o.k    -- 1  combine tables
WHERE     row_condition              -- 2  filter rows
GROUP BY  columns                    -- 3  make buckets
HAVING    group_condition            -- 4  filter buckets
ORDER BY  columns DESC               -- 6  sort
LIMIT     n;                         -- 7  keep the first n
```

## 2. Part 1: The vital few

| Task | SQL |
|---|---|
| Look at a table | `SELECT * FROM genes LIMIT 10;` |
| Pick columns, rename | `SELECT symbol, name AS full_name FROM genes;` |
| Exact match | `WHERE symbol = 'TP53'` |
| List match | `WHERE symbol IN ('BRCA1', 'BRCA2')` |
| Pattern | `WHERE symbol LIKE 'HOXA%'` (`%` any text, `_` one char) |
| Range | `WHERE date_approved BETWEEN '2020-01-01' AND '2020-12-31'` |
| Missing value | `WHERE chromosome IS NULL` (never `= NULL`) |
| Combine | `WHERE a = 1 AND (b = 2 OR c = 3)` |
| Sort | `ORDER BY date_approved DESC, symbol` |
| Top N | `ORDER BY n DESC LIMIT 10` |
| Unique values | `SELECT DISTINCT consequence FROM clinical_variants;` |
| Count rows | `SELECT COUNT(*) FROM genes;` |
| Count per group | `SELECT chromosome, COUNT(*) FROM genes GROUP BY chromosome;` |
| Filter groups | `... GROUP BY hgnc_id HAVING COUNT(*) > 1` |
| List members | `GROUP_CONCAT(symbol, ', ')` |
| Inner join | `FROM clinical_variants v JOIN genes g ON v.hgnc_id = g.hgnc_id` |
| Keep unmatched | `FROM genes g LEFT JOIN gene_proteins p ON g.hgnc_id = p.hgnc_id` |
| Find missing | `LEFT JOIN ... WHERE p.hgnc_id IS NULL` |
| Many-to-many | `genes → gene_group_members → gene_groups` (two joins) |

## 3. Part 2: Power tools

| Task | SQL |
|---|---|
| If / else | `CASE WHEN x > 0 THEN 'pos' ELSE 'neg' END` |
| Pivot counts | `SUM(CASE WHEN cond THEN 1 ELSE 0 END)` |
| Default for NULL | `COALESCE(chromosome, 'unplaced')` |
| Avoid ÷ 0 | `a / NULLIF(b, 0)` |
| Decimal division | `100.0 * a / b` |
| Subquery value | `WHERE n > (SELECT AVG(n) FROM t)` |
| Subquery list | `WHERE hgnc_id IN (SELECT hgnc_id FROM clinical_variants)` |
| Exists | `WHERE EXISTS (SELECT 1 FROM t2 WHERE t2.k = t.k)` |
| Named steps | `WITH step1 AS (...), step2 AS (...) SELECT ... FROM step2;` |
| Inline list | `WITH my(sym) AS (VALUES ('TP53'), ('KRAS')) ...` |
| Text pieces | `substr(s, start, len)`, `instr(s, 'q')`, `replace(s, a, b)`, `a \|\| b` |
| Case | `upper(s)`, `lower(s)`; `GLOB` is case-sensitive, `LIKE` isn't |
| Convert | `CAST('42' AS INTEGER)` |
| Year from date | `strftime('%Y', date_approved)` |
| Days between | `julianday(a) - julianday(b)` |
| Rank within group | `ROW_NUMBER() OVER (PARTITION BY chromosome ORDER BY x DESC)` |
| Share of total | `100.0 * COUNT(*) / SUM(COUNT(*)) OVER ()` |
| Running total | `SUM(n) OVER (ORDER BY year)` |
| Previous row | `LAG(n) OVER (ORDER BY year)` |
| Union / both / minus | `UNION`, `UNION ALL`, `INTERSECT`, `EXCEPT` |

## 4. Part 3: Building databases

| Task | SQL |
|---|---|
| Create table | `CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, x REAL CHECK (x >= 0), g TEXT REFERENCES genes(hgnc_id));` |
| Enforce FKs (SQLite) | `PRAGMA foreign_keys = ON;` |
| Add column | `ALTER TABLE t ADD COLUMN notes TEXT;` |
| Delete table | `DROP TABLE IF EXISTS t;` |
| Insert | `INSERT INTO t (a, b) VALUES (1, 'x'), (2, 'y');` |
| Insert from query | `INSERT INTO t (a, b) SELECT ... ;` |
| Upsert | `... ON CONFLICT (k) DO UPDATE SET v = excluded.v;` |
| Update | `UPDATE t SET b = 'z' WHERE a = 1;` (test the `WHERE` with `SELECT` first!) |
| Delete rows | `DELETE FROM t WHERE a = 1;` |
| Transaction | `BEGIN; ... COMMIT;` or `ROLLBACK;` |
| Index | `CREATE INDEX idx_t_a ON t(a);` |
| Query plan | `EXPLAIN QUERY PLAN SELECT ...;` (`SCAN` = slow, `SEARCH ... INDEX` = fast) |
| View | `CREATE VIEW v AS SELECT ...;` |

## 5. Ten gotchas

1. Text in single quotes: `'TP53'`.
2. `NULL` needs `IS NULL` / `IS NOT NULL`, and it slips through both `=` and `<>`.
3. `COUNT(col)` skips NULLs; `COUNT(*)` doesn't.
4. `LIMIT` without `ORDER BY` returns arbitrary rows.
5. Chromosome `'10'` sorts before `'2'` as text: use a sort key.
6. `WHERE` can't use aggregates; that's what `HAVING` is for.
7. Every selected column must be grouped or aggregated.
8. Joining to a one-to-many table multiplies rows; use `COUNT(DISTINCT ...)`.
9. `NOT IN (subquery)` returns nothing if the subquery has a NULL; use `NOT EXISTS`.
10. Never `UPDATE` or `DELETE` without a `WHERE` you've tested.

## 6. `sqlite3` shell essentials

```text
sqlite3 data/biodb.sqlite
.headers on
.mode box
.tables
.schema genes
.output results.csv   (then .mode csv, run query, .output stdout)
.quit
```
