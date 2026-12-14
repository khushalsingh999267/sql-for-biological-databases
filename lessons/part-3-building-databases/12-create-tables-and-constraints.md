# Lesson 12: Designing tables with `CREATE TABLE` and constraints

> Part 3, Building Databases · Time: 35 min · Previous: [Lesson 11](../part-2-power-tools/11-set-operations.md) · Next: [Lesson 13, Changing data](13-insert-update-delete.md)

## 1. Why this matters

Up to now you've only read data. At some point you'll store your own, maybe lab samples or pipeline output. If you set the right constraints, the database refuses bad rows before they reach your analysis. I've lost more time to a stray "Treated " with a trailing space than to any SQL bug, and a one-line `CHECK` would have caught it.

> All examples in Part 3 change the database. When you follow along, use a copy: `cp data/biodb.sqlite data/practice.sqlite`. (The automated lesson checker runs each lesson on a throw-away in-memory copy.)

## 2. Data types in SQLite

SQLite is relaxed about types (it uses "type affinity"), but declaring them documents your intent and matters in other databases.

| Type | Use for | Biology examples |
|---|---|---|
| `INTEGER` | whole numbers | read counts, positions, Entrez IDs |
| `REAL` | decimals | expression values, p-values, concentrations |
| `TEXT` | strings, ISO dates | symbols, sequences, `'2025-03-01'` |
| `BLOB` | raw bytes | rarely: images, binary files |

> Tip: store chromosome names as `TEXT` (because of `X`, `Y`, `MT`) and genomic positions as `INTEGER`. Never store numbers you'll compute with as text.

## 3. Constraints

| Constraint | Guarantees |
|---|---|
| `PRIMARY KEY` | each row has a unique, non-missing identifier |
| `NOT NULL` | value must be present |
| `UNIQUE` | no two rows share this value |
| `CHECK (...)` | value passes a rule you define |
| `DEFAULT x` | value used when none is given |
| `REFERENCES other(col)` | foreign key: value must exist in the other table |

> In SQLite, foreign keys are only enforced after `PRAGMA foreign_keys = ON;` (run it once per connection). Most other databases enforce them always.

## 4. A small lab-results schema

We'll model an RNA-seq experiment: samples, and expression measurements of our genes in those samples.

```text
lab_samples 1 ──< expression_results >── 1 genes
```

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE lab_samples (
    sample_id     TEXT PRIMARY KEY,                     -- e.g. 'S01'
    tissue        TEXT NOT NULL,
    condition     TEXT NOT NULL CHECK (condition IN ('control', 'treated')),
    collected_on  TEXT,                                 -- ISO date
    rin           REAL CHECK (rin BETWEEN 0 AND 10),    -- RNA integrity number
    notes         TEXT DEFAULT ''
);

CREATE TABLE expression_results (
    result_id   INTEGER PRIMARY KEY,                    -- auto-numbered
    sample_id   TEXT NOT NULL REFERENCES lab_samples(sample_id),
    hgnc_id     TEXT NOT NULL REFERENCES genes(hgnc_id),
    tpm         REAL NOT NULL CHECK (tpm >= 0),         -- transcripts per million
    UNIQUE (sample_id, hgnc_id)                         -- one value per gene per sample
);
```

<!-- result -->
Output:

*Statement ran successfully (it returns no rows).*
<!-- /result -->

Check the tables exist:

```sql
SELECT name, sql
FROM sqlite_master
WHERE name IN ('lab_samples', 'expression_results');
```

<!-- result -->
Output:

| name | sql |
|---|---|
| lab_samples | CREATE TABLE lab_samples ( sample_id TEXT PRIMARY KEY, -- e.g. 'S01' tissue TEXT NOT NULL, condition TEXT NOT NULL CHECK (condition IN ('control', 'treated')), collected_on TEXT, -- ISO date rin REAL CHECK (rin BETWEEN 0 AND 10), -- RNA integrity number notes TEXT DEFAULT '' ) |
| expression_results | CREATE TABLE expression_results ( result_id INTEGER PRIMARY KEY, -- auto-numbered sample_id TEXT NOT NULL REFERENCES lab_samples(sample_id), hgnc_id TEXT NOT NULL REFERENCES genes(hgnc_id), tpm REAL NOT NULL CHECK (tpm >= 0), -- transcripts per million UNIQUE (sample_id, hgnc_id) -- one value per gene per sample ) |

*2 rows.*
<!-- /result -->

A few design decisions worth noticing:

1. `expression_results` stores `hgnc_id`, not the gene symbol. Symbols change (remember `GBA` → `GBA1`); stable IDs don't.
2. `UNIQUE (sample_id, hgnc_id)` is a composite constraint: the pair must be unique, so you can't accidentally load the same sample twice.
3. `INTEGER PRIMARY KEY` in SQLite auto-assigns 1, 2, 3, ... if you don't give a value.

## 5. Watching constraints protect you

Add some valid rows first (`INSERT` is covered fully in the next lesson):

```sql
INSERT INTO lab_samples (sample_id, tissue, condition, collected_on, rin)
VALUES ('S01', 'liver', 'control', '2025-03-01', 9.1),
       ('S02', 'liver', 'treated', '2025-03-01', 8.7);

SELECT * FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | tissue | condition | collected_on | rin | notes |
|---|---|---|---|---|---|
| S01 | liver | control | 2025-03-01 | 9.1 |  |
| S02 | liver | treated | 2025-03-01 | 8.7 |  |

*2 rows.*
<!-- /result -->

Now try to break the rules. Each of these is rejected:

A condition that isn't allowed by the `CHECK`:

```sql error
INSERT INTO lab_samples (sample_id, tissue, condition) VALUES ('S03', 'liver', 'Treated ');
```

<!-- result -->
Output: this fails with `Error: CHECK constraint failed: condition IN ('control', 'treated')`
<!-- /result -->

A duplicate primary key:

```sql error
INSERT INTO lab_samples (sample_id, tissue, condition) VALUES ('S01', 'kidney', 'control');
```

<!-- result -->
Output: this fails with `Error: UNIQUE constraint failed: lab_samples.sample_id`
<!-- /result -->

A missing required value:

```sql error
INSERT INTO lab_samples (sample_id, condition) VALUES ('S04', 'control');
```

<!-- result -->
Output: this fails with `Error: NOT NULL constraint failed: lab_samples.tissue`
<!-- /result -->

An expression value for a gene that doesn't exist (foreign key):

```sql error
INSERT INTO expression_results (sample_id, hgnc_id, tpm) VALUES ('S01', 'HGNC:0', 12.5);
```

<!-- result -->
Output: this fails with `Error: FOREIGN KEY constraint failed`
<!-- /result -->

A negative TPM:

```sql error
INSERT INTO expression_results (sample_id, hgnc_id, tpm) VALUES ('S01', 'HGNC:11998', -3);
```

<!-- result -->
Output: this fails with `Error: CHECK constraint failed: tpm >= 0`
<!-- /result -->

Without these constraints, every one of those mistakes would have slipped silently into your results.

## 6. Changing a table: `ALTER TABLE`

Add a column after the fact:

```sql
ALTER TABLE lab_samples ADD COLUMN donor_age INTEGER CHECK (donor_age >= 0);

SELECT sample_id, tissue, donor_age FROM lab_samples;
```

<!-- result -->
Output:

| sample_id | tissue | donor_age |
|---|---|---|
| S01 | liver | NULL |
| S02 | liver | NULL |

*2 rows.*
<!-- /result -->

SQLite supports `ADD COLUMN`, `RENAME COLUMN`, `RENAME TO` and `DROP COLUMN`. For bigger changes the usual pattern is: create a new table, copy the data across, drop the old one, rename.

## 7. Removing a table: `DROP TABLE`

```sql
CREATE TABLE scratch (x INTEGER);
DROP TABLE IF EXISTS scratch;

SELECT COUNT(*) AS scratch_tables_left FROM sqlite_master WHERE name = 'scratch';
```

<!-- result -->
Output:

| scratch_tables_left |
|---|
| 0 |

*1 row.*
<!-- /result -->

`DROP TABLE` deletes the table and all its data, with no undo. `IF EXISTS` stops an error when it's already gone.

## 8. Design checklist

1. One table per *kind of thing* (samples, genes, results); one row per *instance*.
2. Every table has a primary key. Prefer stable IDs (`HGNC:11998`, `ENSG...`) over names.
3. Repeated information goes in its own table, linked by a foreign key.
4. Put the rules of your experiment into `NOT NULL`, `CHECK` and `UNIQUE`.
5. Name things consistently: `snake_case`, plural table names, `_id` suffix for keys.

## 9. Exercises

1. Create a table `primers` with: `primer_id` (integer primary key), `hgnc_id` (must exist in `genes`), `sequence` (required, only letters A/C/G/T ,  hint: `CHECK (sequence NOT GLOB '*[^ACGT]*')`), `tm_celsius` (between 40 and 80).
2. Insert a valid primer for `TP53` (`HGNC:11998`), then show that a primer containing `N` is rejected.

<details>
<summary>Solutions</summary>

```sql
CREATE TABLE primers (
    primer_id   INTEGER PRIMARY KEY,
    hgnc_id     TEXT NOT NULL REFERENCES genes(hgnc_id),
    sequence    TEXT NOT NULL CHECK (length(sequence) > 0 AND sequence NOT GLOB '*[^ACGT]*'),
    tm_celsius  REAL CHECK (tm_celsius BETWEEN 40 AND 80)
);

INSERT INTO primers (hgnc_id, sequence, tm_celsius)
VALUES ('HGNC:11998', 'GTCCCAAGCAATGGATGATT', 58.4);

SELECT * FROM primers;
```

<!-- result -->
Output:

| primer_id | hgnc_id | sequence | tm_celsius |
|---|---|---|---|
| 1 | HGNC:11998 | GTCCCAAGCAATGGATGATT | 58.4 |

*1 row.*
<!-- /result -->

```sql error
INSERT INTO primers (hgnc_id, sequence, tm_celsius)
VALUES ('HGNC:11998', 'GTCCCAAGCANTGGATGATT', 58.0);
```

<!-- result -->
Output: this fails with `Error: CHECK constraint failed: length(sequence) > 0 AND sequence NOT GLOB '*[^ACGT]*'`
<!-- /result -->

</details>

In one line: primary keys identify rows, foreign keys link tables, and `NOT NULL`, `CHECK` and `UNIQUE` keep bad data out.
