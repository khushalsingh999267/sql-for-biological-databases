# Lesson 06: How a query really runs (and how to write one)

> Part 1, The Vital Few · Time: 25 min · Previous: [Lesson 05](05-joins.md) · Next: [Lesson 07, `CASE` and `NULL` handling](../part-2-power-tools/07-case-and-null-handling.md)

## 1. Why this matters

You've met the six clauses that do most of the work. This lesson covers the order the database runs them in, and a method I use to turn a biology question into a query. Once the order makes sense, a lot of error messages stop being mysterious.

## 2. Written order vs. execution order

You write a query in this order:

```sql norun
SELECT    ...   -- 5
FROM      ...   -- 1  (and JOIN ... ON ...)
WHERE     ...   -- 2
GROUP BY  ...   -- 3
HAVING    ...   -- 4
ORDER BY  ...   -- 6
LIMIT     ...;  -- 7
```

The database runs it in the numbered order:

| Step | Clause | What happens |
|---|---|---|
| 1 | `FROM` / `JOIN` | Gather the tables and match rows |
| 2 | `WHERE` | Throw away rows that fail the condition |
| 3 | `GROUP BY` | Put the remaining rows into buckets |
| 4 | `HAVING` | Throw away buckets that fail the condition |
| 5 | `SELECT` | Compute the output columns (and aliases) |
| 6 | `ORDER BY` | Sort the output |
| 7 | `LIMIT` | Keep the first *n* rows |

This explains three classic puzzles:

1. Why can't `WHERE` use `COUNT(*)`? Because groups don't exist yet at step 2. Use `HAVING` (step 4).
2. Why can `ORDER BY` use a column alias from `SELECT`? Because `ORDER BY` (step 6) runs after `SELECT` (step 5).
3. Why can't `WHERE` use a `SELECT` alias? Standard SQL forbids it because `WHERE` runs first. (SQLite is lenient and often allows it; PostgreSQL does not. Don't rely on it.)

```sql error
SELECT chromosome, COUNT(*) AS n
FROM genes
WHERE COUNT(*) > 2000
GROUP BY chromosome;
```

<!-- result -->
Output: this fails with `Error: misuse of aggregate: COUNT()`
<!-- /result -->

Fixed:

```sql
SELECT chromosome, COUNT(*) AS n
FROM genes
GROUP BY chromosome
HAVING COUNT(*) > 2000
ORDER BY n DESC;
```

<!-- result -->
Output:

| chromosome | n |
|---|---|
| 1 | 4301 |
| 2 | 3065 |
| 6 | 2723 |
| 3 | 2585 |
| 11 | 2564 |
| 19 | 2294 |
| 5 | 2263 |
| 7 | 2242 |
| 17 | 2123 |
| 12 | 2107 |

*11 rows; first 10 shown.*
<!-- /result -->

## 3. A five-step recipe for any question

Take this question: *"For each chromosome, how many protein-coding genes are kinases (have an EC number starting with 2.7)? Show the top 5."*

1. What does one output row represent? One chromosome. → `GROUP BY chromosome`
2. Which tables hold the facts? Gene type in `locus_types`, EC numbers in `gene_enzymes`, chromosome in `genes`. → `FROM genes JOIN locus_types JOIN gene_enzymes`
3. Which rows qualify? Protein-coding, EC like `2.7.%`. → `WHERE`
4. What do you calculate? Number of distinct genes (one gene can have several EC numbers!). → `COUNT(DISTINCT g.hgnc_id)`
5. How should it be presented? Biggest first, five rows, ties broken by chromosome. → `ORDER BY ... DESC, ... LIMIT 5`

```sql
SELECT g.chromosome,
       COUNT(DISTINCT g.hgnc_id) AS kinase_genes
FROM genes AS g
JOIN locus_types  AS lt ON g.locus_type_id = lt.locus_type_id
JOIN gene_enzymes AS e  ON g.hgnc_id       = e.hgnc_id
WHERE lt.locus_group = 'protein-coding gene'
  AND e.ec_number LIKE '2.7.%'
GROUP BY g.chromosome
ORDER BY kinase_genes DESC, g.chromosome   -- tie-break so the order is stable
LIMIT 5;
```

<!-- result -->
Output:

| chromosome | kinase_genes |
|---|---|
| 1 | 34 |
| 17 | 26 |
| 19 | 21 |
| 3 | 21 |
| 10 | 17 |

*5 rows.*
<!-- /result -->

> EC class 2.7 is "transferring phosphorus-containing groups", which includes protein kinases.

## 4. Build queries step by step

I almost never write a long query in one go. I grow it and run it after each step:

```sql
-- Step 1: does the join work? Look at a few rows.
SELECT g.symbol, e.ec_number
FROM genes AS g
JOIN gene_enzymes AS e ON g.hgnc_id = e.hgnc_id
LIMIT 5;
```

<!-- result -->
Output:

| symbol | ec_number |
|---|---|
| A4GALT | 2.4.1.228 |
| AACS | 6.2.1.16 |
| AADAC | 3.1.1.3 |
| AADAT | 2.6.1.39 |
| AADAT | 2.6.1.7 |

*5 rows.*
<!-- /result -->

```sql
-- Step 2: add the filter, check it looks right.
SELECT g.symbol, e.ec_number
FROM genes AS g
JOIN gene_enzymes AS e ON g.hgnc_id = e.hgnc_id
WHERE e.ec_number LIKE '2.7.11.%'      -- serine/threonine protein kinases
LIMIT 5;
```

<!-- result -->
Output:

| symbol | ec_number |
|---|---|
| ACVRL1 | 2.7.11.30 |
| AKT1 | 2.7.11.1 |
| AKT2 | 2.7.11.1 |
| AKT3 | 2.7.11.1 |
| ERN1 | 2.7.11.1 |

*5 rows.*
<!-- /result -->

```sql
-- Step 3: only now aggregate.
SELECT COUNT(DISTINCT g.hgnc_id) AS ser_thr_kinases
FROM genes AS g
JOIN gene_enzymes AS e ON g.hgnc_id = e.hgnc_id
WHERE e.ec_number LIKE '2.7.11.%';
```

<!-- result -->
Output:

| ser_thr_kinases |
|---|
| 97 |

*1 row.*
<!-- /result -->

## 5. Style guide (makes your SQL readable to others and to future you)

1. Keywords in UPPERCASE, table and column names in lowercase.
2. One clause per line; indent `AND` and `ON` lines.
3. Short, meaningful table aliases (`g` for genes, `v` for variants).
4. Always prefix columns with the alias once more than one table is involved.
5. Comment the *why*, not the *what*: `-- 1 = protein-coding` beats `-- filter`.

## 6. Part 1 checkpoint

If you can answer these without scrolling up, you're ready for Part 2:

1. How many pathogenic variants are in genes on chromosome 7?
2. Which 5 gene groups have the most members on chromosome X?
3. List every gene with a curated variant whose gene name contains "cytochrome".

<details>
<summary>Solutions</summary>

```sql
SELECT COUNT(*) AS pathogenic_on_chr7
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id
WHERE v.clinical_significance = 'pathogenic'
  AND g.chromosome = '7';
```

<!-- result -->
Output:

| pathogenic_on_chr7 |
|---|
| 3 |

*1 row.*
<!-- /result -->

```sql
SELECT gg.group_name, COUNT(*) AS members_on_x
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id  = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE g.chromosome = 'X'
GROUP BY gg.group_id, gg.group_name
ORDER BY members_on_x DESC
LIMIT 5;
```

<!-- result -->
Output:

| group_name | members_on_x |
|---|---|
| Antisense RNAs | 65 |
| MicroRNAs | 55 |
| Proteins encoded by multiple genes | 53 |
| Long independently transcribed non-coding RNAs | 43 |
| MAGE family | 36 |

*5 rows.*
<!-- /result -->

```sql
SELECT DISTINCT g.symbol, g.name
FROM genes AS g
JOIN clinical_variants AS v ON g.hgnc_id = v.hgnc_id
WHERE g.name LIKE '%cytochrome%';
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| CYP2C9 | cytochrome P450 family 2 subfamily C member 9 |
| CYP2C19 | cytochrome P450 family 2 subfamily C member 19 |
| CYP2D6 | cytochrome P450 family 2 subfamily D member 6 (gene/pseudogene) |

*3 rows.*
<!-- /result -->

</details>

In one line: the database runs `FROM`, `WHERE`, `GROUP BY`, `HAVING`, `SELECT`, `ORDER BY`, `LIMIT`, in that order. Build your query in small steps and check each one.
