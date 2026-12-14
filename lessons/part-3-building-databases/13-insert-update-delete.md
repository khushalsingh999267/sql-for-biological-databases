# Lesson 13: Changing data with `INSERT`, `UPDATE`, `DELETE` and transactions

> Part 3, Building Databases · Time: 35 min · Previous: [Lesson 12](12-create-tables-and-constraints.md) · Next: [Lesson 14, Indexes and views](14-indexes-views-and-performance.md)

## 1. Why this matters

Pipelines load results and curators fix annotations. Inserts, updates and deletes are how that happens. They're also the only commands in this course that can destroy data, so the habits in this lesson matter more than the syntax.

> Practise on a copy: `cp data/biodb.sqlite data/practice.sqlite`.

We'll reuse the lab tables from Lesson 12:

```sql silent
PRAGMA foreign_keys = ON;

CREATE TABLE lab_samples (
    sample_id     TEXT PRIMARY KEY,
    tissue        TEXT NOT NULL,
    condition     TEXT NOT NULL CHECK (condition IN ('control', 'treated')),
    collected_on  TEXT,
    rin           REAL CHECK (rin BETWEEN 0 AND 10),
    notes         TEXT DEFAULT ''
);

CREATE TABLE expression_results (
    result_id   INTEGER PRIMARY KEY,
    sample_id   TEXT NOT NULL REFERENCES lab_samples(sample_id),
    hgnc_id     TEXT NOT NULL REFERENCES genes(hgnc_id),
    tpm         REAL NOT NULL CHECK (tpm >= 0),
    UNIQUE (sample_id, hgnc_id)
);
```

## 2. `INSERT`: add rows

### a. One or many rows

Always list the columns: it documents the query and keeps it working if columns are added later.

```sql
INSERT INTO lab_samples (sample_id, tissue, condition, collected_on, rin)
VALUES ('S01', 'liver', 'control', '2025-03-01', 9.1),
       ('S02', 'liver', 'control', '2025-03-01', 8.8),
       ('S03', 'liver', 'treated', '2025-03-02', 8.5),
       ('S04', 'liver', 'treated', '2025-03-02', 6.2);

SELECT * FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | tissue | condition | collected_on | rin | notes |
|---|---|---|---|---|---|
| S01 | liver | control | 2025-03-01 | 9.1 |  |
| S02 | liver | control | 2025-03-01 | 8.8 |  |
| S03 | liver | treated | 2025-03-02 | 8.5 |  |
| S04 | liver | treated | 2025-03-02 | 6.2 |  |

*4 rows.*
<!-- /result -->

`notes` was not given, so it got its `DEFAULT` (empty text).

### b. `INSERT ... SELECT`: insert the result of a query

Instead of typing IDs, look them up. Here we load (made-up, illustrative) TPM values for a handful of genes in sample S01, matching symbols to `hgnc_id` with a join. In PostgreSQL you could name the columns of an inline `VALUES` list directly, but SQLite rejects that syntax:

```sql error
INSERT INTO expression_results (sample_id, hgnc_id, tpm)
SELECT 'S01', g.hgnc_id, v.tpm
FROM (VALUES ('ALB', 15230.0), ('APOE', 2210.5)) AS v(symbol, tpm)
JOIN genes AS g ON g.symbol = v.symbol;
```

<!-- result -->
Output: this fails with `Error: near "(": syntax error`
<!-- /result -->

A CTE does the same job and works everywhere:

```sql
WITH v(symbol, tpm) AS (
    VALUES ('ALB', 15230.0), ('APOE', 2210.5), ('CYP2C9', 410.2), ('HBB', 3.1), ('INS', 0.0)
)
INSERT INTO expression_results (sample_id, hgnc_id, tpm)
SELECT 'S01', g.hgnc_id, v.tpm
FROM v
JOIN genes AS g ON g.symbol = v.symbol;

SELECT e.sample_id, g.symbol, e.tpm
FROM expression_results AS e
JOIN genes AS g ON e.hgnc_id = g.hgnc_id
ORDER BY e.tpm DESC;
```

<!-- result -->
Output:

| sample_id | symbol | tpm |
|---|---|---|
| S01 | ALB | 15230.0 |
| S01 | APOE | 2210.5 |
| S01 | CYP2C9 | 410.2 |
| S01 | HBB | 3.1 |
| S01 | INS | 0.0 |

*5 rows.*
<!-- /result -->

Different databases support slightly different syntax. Reading the error message and trying a portable alternative is part of the skill.

### c. Upsert: insert, or update if it already exists

Re-running a pipeline shouldn't crash on duplicates. `ON CONFLICT ... DO UPDATE` (SQLite 3.24+, PostgreSQL) updates the existing row instead:

```sql
INSERT INTO expression_results (sample_id, hgnc_id, tpm)
VALUES ('S01', 'HGNC:613', 2300.0)            -- APOE again, corrected value
ON CONFLICT (sample_id, hgnc_id) DO UPDATE SET tpm = excluded.tpm;

SELECT e.sample_id, g.symbol, e.tpm
FROM expression_results AS e
JOIN genes AS g ON e.hgnc_id = g.hgnc_id
WHERE g.symbol = 'APOE';
```

<!-- result -->
Output:

| sample_id | symbol | tpm |
|---|---|---|
| S01 | APOE | 2300.0 |

*1 row.*
<!-- /result -->

`excluded` refers to the row you tried to insert. Use `ON CONFLICT DO NOTHING` (or `INSERT OR IGNORE`) to skip duplicates instead.

## 3. `UPDATE`: change existing rows

```sql norun
UPDATE table
SET    column = new_value, other = other_value
WHERE  condition;               -- which rows to change
```

> Write the `WHERE` first, test it with a `SELECT`, and only then turn it into an `UPDATE`. An `UPDATE` without `WHERE` changes every row.

Flag low-quality samples (RIN below 7):

```sql
SELECT sample_id, rin FROM lab_samples WHERE rin < 7;       -- 1. check which rows
```

<!-- result -->
Output:

| sample_id | rin |
|---|---|
| S04 | 6.2 |

*1 row.*
<!-- /result -->

```sql
UPDATE lab_samples                                          -- 2. then update them
SET notes = 'low RIN: exclude from DE analysis'
WHERE rin < 7;

SELECT sample_id, rin, notes FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | rin | notes |
|---|---|---|
| S01 | 9.1 |  |
| S02 | 8.8 |  |
| S03 | 8.5 |  |
| S04 | 6.2 | low RIN: exclude from DE analysis |

*4 rows.*
<!-- /result -->

`UPDATE` can also compute new values from existing ones. Add a column holding TPM rounded to a whole number:

```sql
ALTER TABLE expression_results ADD COLUMN tpm_rounded INTEGER;

UPDATE expression_results SET tpm_rounded = CAST(ROUND(tpm) AS INTEGER);

SELECT sample_id, hgnc_id, tpm, tpm_rounded FROM expression_results;
```

<!-- result -->
Output:

| sample_id | hgnc_id | tpm | tpm_rounded |
|---|---|---|---|
| S01 | HGNC:399 | 15230.0 | 15230 |
| S01 | HGNC:613 | 2300.0 | 2300 |
| S01 | HGNC:2623 | 410.2 | 410 |
| S01 | HGNC:4827 | 3.1 | 3 |
| S01 | HGNC:6081 | 0.0 | 0 |

*5 rows.*
<!-- /result -->

## 4. `DELETE`: remove rows

```sql norun
DELETE FROM table WHERE condition;
```

The same rule applies: `SELECT` with your `WHERE` first. `DELETE FROM table;` with no `WHERE` empties the whole table.

Foreign keys protect you here too. You can't delete a sample that still has results:

```sql error
DELETE FROM lab_samples WHERE sample_id = 'S01';
```

<!-- result -->
Output: this fails with `Error: FOREIGN KEY constraint failed`
<!-- /result -->

Delete the children first, then the parent. Remove the low-quality sample S04 (it has no results yet, so this works):

```sql
DELETE FROM lab_samples WHERE sample_id = 'S04';

SELECT sample_id, notes FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | notes |
|---|---|
| S01 |  |
| S02 |  |
| S03 |  |

*3 rows.*
<!-- /result -->

## 5. Transactions: all or nothing

A transaction groups several changes so they either *all* happen or *none* do. If your load script crashes halfway, you don't end up with half a sample.

```sql norun
BEGIN;            -- start
  ...changes...
COMMIT;           -- make them permanent
-- or
ROLLBACK;         -- undo everything since BEGIN
```

Watch `ROLLBACK` undo a mistake:

```sql
BEGIN;
DELETE FROM expression_results;                       -- oops, no WHERE!
SELECT COUNT(*) AS rows_inside_transaction FROM expression_results;
```

<!-- result -->
Output:

| rows_inside_transaction |
|---|
| 0 |

*1 row.*
<!-- /result -->

```sql
ROLLBACK;
SELECT COUNT(*) AS rows_after_rollback FROM expression_results;
```

<!-- result -->
Output:

| rows_after_rollback |
|---|
| 5 |

*1 row.*
<!-- /result -->

And a successful batch:

```sql
BEGIN;
INSERT INTO lab_samples (sample_id, tissue, condition) VALUES ('S05', 'kidney', 'control');
INSERT INTO expression_results (sample_id, hgnc_id, tpm)
    SELECT 'S05', hgnc_id, 120.0 FROM genes WHERE symbol = 'UMOD';
COMMIT;

SELECT s.sample_id, s.tissue, COUNT(e.result_id) AS n_results
FROM lab_samples AS s
LEFT JOIN expression_results AS e ON s.sample_id = e.sample_id
GROUP BY s.sample_id, s.tissue;
```

<!-- result -->
Output:

| sample_id | tissue | n_results |
|---|---|---|
| S01 | liver | 5 |
| S02 | liver | 0 |
| S03 | liver | 0 |
| S05 | kidney | 1 |

*4 rows.*
<!-- /result -->

Transactions also make bulk loading much faster: 100,000 inserts in one transaction can be 100x quicker than 100,000 separate ones.

## 6. Safety habits

1. Back up before big changes: `cp biodb.sqlite biodb.backup.sqlite` or `.backup` in the `sqlite3` shell.
2. `SELECT` your `WHERE` before every `UPDATE`/`DELETE`.
3. Wrap multi-step changes in `BEGIN ... COMMIT`.
4. Let constraints and foreign keys catch mistakes for you.

## 7. Exercises

1. Insert sample `S06` (lung, treated, RIN 9.5) and give it TPM values for `SFTPC` (8000) and `ALB` (2.5) using `INSERT ... SELECT` with a CTE.
2. Set the `notes` of every treated sample to `'drug X, 10 uM'`.
3. Inside a transaction, delete all expression results with TPM below 5, check the count, then roll back.

<details>
<summary>Solutions</summary>

```sql
INSERT INTO lab_samples (sample_id, tissue, condition, rin)
VALUES ('S06', 'lung', 'treated', 9.5);

WITH v(symbol, tpm) AS (VALUES ('SFTPC', 8000.0), ('ALB', 2.5))
INSERT INTO expression_results (sample_id, hgnc_id, tpm)
SELECT 'S06', g.hgnc_id, v.tpm FROM v JOIN genes AS g ON g.symbol = v.symbol;

SELECT e.sample_id, g.symbol, e.tpm
FROM expression_results AS e JOIN genes AS g ON e.hgnc_id = g.hgnc_id
WHERE e.sample_id = 'S06';
```

<!-- result -->
Output:

| sample_id | symbol | tpm |
|---|---|---|
| S06 | SFTPC | 8000.0 |
| S06 | ALB | 2.5 |

*2 rows.*
<!-- /result -->

```sql
UPDATE lab_samples SET notes = 'drug X, 10 uM' WHERE condition = 'treated';

SELECT sample_id, condition, notes FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | condition | notes |
|---|---|---|
| S01 | control |  |
| S02 | control |  |
| S03 | treated | drug X, 10 uM |
| S05 | control |  |
| S06 | treated | drug X, 10 uM |

*5 rows.*
<!-- /result -->

```sql
BEGIN;
DELETE FROM expression_results WHERE tpm < 5;
SELECT COUNT(*) AS remaining FROM expression_results;
```

<!-- result -->
Output:

| remaining |
|---|
| 5 |

*1 row.*
<!-- /result -->

```sql
ROLLBACK;
SELECT COUNT(*) AS restored FROM expression_results;
```

<!-- result -->
Output:

| restored |
|---|
| 8 |

*1 row.*
<!-- /result -->

</details>

In one line: test every `WHERE` with a `SELECT` before you `UPDATE` or `DELETE`, and wrap related changes in a transaction.
