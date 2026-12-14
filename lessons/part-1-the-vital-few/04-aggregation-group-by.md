# Lesson 04: Counting and summarising with `GROUP BY`

> Part 1, The Vital Few · Time: 35 min · Previous: [Lesson 03](03-sorting-limiting-distinct.md) · Next: [Lesson 05, Joins](05-joins.md)

## 1. Why this matters

How many genes sit on each chromosome? Which gene families are the biggest? Table 1 of a typical genomics paper is full of counts like these. Aggregation is how you get them: many rows go in, a few summary rows come out.

## 2. Aggregate functions

| Function | Returns |
|---|---|
| `COUNT(*)` | number of rows |
| `COUNT(column)` | number of rows where `column` is not NULL |
| `COUNT(DISTINCT column)` | number of different non-NULL values |
| `SUM(column)`, `AVG(column)` | total, mean |
| `MIN(column)`, `MAX(column)` | smallest, largest (works on text and dates too) |
| `GROUP_CONCAT(column, ', ')` | joins values into one text (SQLite; `STRING_AGG` in PostgreSQL) |

## 3. Worked examples

### a. One summary for the whole table

```sql
SELECT COUNT(*)                     AS total_genes,
       COUNT(ensembl_gene_id)       AS with_ensembl_id,
       COUNT(DISTINCT chromosome)   AS chromosomes_used,
       MIN(date_approved)           AS first_approved,
       MAX(date_approved)           AS last_approved
FROM genes;
```

<!-- result -->
Output:

| total_genes | with_ensembl_id | chromosomes_used | first_approved | last_approved |
|---|---|---|---|---|
| 45632 | 42973 | 25 | 1986-01-01 | 2026-12-04 |

*1 row.*
<!-- /result -->

Notice `COUNT(*)` and `COUNT(ensembl_gene_id)` differ: that gap is the number of genes with no Ensembl ID.

### b. `GROUP BY`, one summary per group

`GROUP BY` splits rows into buckets that share a value, then runs the aggregate on each bucket.

```sql
SELECT chromosome, COUNT(*) AS n_genes
FROM genes
GROUP BY chromosome
ORDER BY n_genes DESC;
```

<!-- result -->
Output:

| chromosome | n_genes |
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

*26 rows; first 10 shown.*
<!-- /result -->

Chromosome 1 is the largest chromosome and also carries the most genes. The `NULL` group collects the genes with no chromosome.

Think of it like this:

```text
genes table                         GROUP BY chromosome            COUNT(*)
-----------------------             ---------------------           --------
A1BG      19          ┐             19 → A1BG, ...                  19 → 2,294
A1CF      10          ├──────────▶  10 → A1CF, ...          ───▶   10 → 1,747
A2M       12          ┘             12 → A2M, A2M-AS1, ...          12 → 2,107
```

### c. Group by several columns

Variants per significance and origin:

```sql
SELECT clinical_significance, origin, COUNT(*) AS n_variants
FROM clinical_variants
GROUP BY clinical_significance, origin
ORDER BY n_variants DESC;
```

<!-- result -->
Output:

| clinical_significance | origin | n_variants |
|---|---|---|
| drug response | germline | 7 |
| pathogenic | germline | 6 |
| risk factor | germline | 5 |
| trait | germline | 3 |
| pathogenic | somatic | 2 |

*5 rows.*
<!-- /result -->

### d. `HAVING`, filter the groups

`WHERE` filters rows before grouping. `HAVING` filters groups after grouping, so it can use aggregates.

Genes with more than one curated variant:

```sql
SELECT hgnc_id, COUNT(*) AS n_variants
FROM clinical_variants
GROUP BY hgnc_id
HAVING COUNT(*) > 1;
```

<!-- result -->
Output:

| hgnc_id | n_variants |
|---|---|
| HGNC:1884 | 2 |
| HGNC:2623 | 2 |
| HGNC:613 | 2 |

*3 rows.*
<!-- /result -->

Both in one query: among protein-coding genes only (`WHERE`), which chromosomes have more than 1,000 of them (`HAVING`)?

```sql
SELECT chromosome, COUNT(*) AS protein_coding_genes
FROM genes
WHERE locus_type_id = 1            -- protein-coding (rows filtered first)
GROUP BY chromosome
HAVING COUNT(*) > 1000             -- groups filtered after counting
ORDER BY protein_coding_genes DESC;
```

<!-- result -->
Output:

| chromosome | protein_coding_genes |
|---|---|
| 1 | 2003 |
| 19 | 1397 |
| 11 | 1281 |
| 2 | 1212 |
| 17 | 1141 |
| 3 | 1035 |
| 6 | 1008 |
| 12 | 1001 |

*8 rows.*
<!-- /result -->

### e. `GROUP_CONCAT` to list members

Which conditions does each significance category cover?

```sql
SELECT clinical_significance,
       COUNT(*) AS n,
       GROUP_CONCAT(legacy_name, '; ') AS variants
FROM clinical_variants
GROUP BY clinical_significance;
```

<!-- result -->
Output:

| clinical_significance | n | variants |
|---|---|---|
| drug response | 7 | CYP2C9*2; CYP2C9*3; VKORC1 -1639G>A; CYP2C19*2; CYP2D6*4; SLCO1B1*5; ALDH2*2 (E487K) |
| pathogenic | 8 | HbS (E6V); F508del; G551D; C282Y; R408W; N370S; V600E; G12D |
| risk factor | 5 | Factor V Leiden (R506Q); APOE e4 (C112R); APOE e2 (R158C); Q141K; C677T |
| trait | 3 | LCT -13910C>T; HERC2 eye colour SNP; R577X |

*4 rows.*
<!-- /result -->

### f. Percentages

Mix aggregates with arithmetic. Multiply by `100.0` (not `100`) so SQLite does decimal, not whole-number, division.

```sql
SELECT chromosome,
       COUNT(*)                                                      AS n_genes,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM genes), 2)    AS pct_of_all_genes
FROM genes
GROUP BY chromosome
ORDER BY n_genes DESC
LIMIT 5;
```

<!-- result -->
Output:

| chromosome | n_genes | pct_of_all_genes |
|---|---|---|
| 1 | 4301 | 9.43 |
| 2 | 3065 | 6.72 |
| 6 | 2723 | 5.97 |
| 3 | 2585 | 5.66 |
| 11 | 2564 | 5.62 |

*5 rows.*
<!-- /result -->

(The `(SELECT COUNT(*) FROM genes)` inside is a *subquery*; Lesson 08 covers them properly.)

## 4. The one rule of `GROUP BY`

Every column in `SELECT` must either be in the `GROUP BY` or inside an aggregate function.

```sql norun
-- Wrong: which symbol should SQL show for a chromosome with 2,000 genes?
SELECT chromosome, symbol, COUNT(*) FROM genes GROUP BY chromosome;
```

PostgreSQL and most other databases reject this. SQLite runs it but shows an arbitrary `symbol` from each group, which is a silent bug. Don't rely on it.

## 5. Common mistakes

| Mistake | Fix |
|---|---|
| `WHERE COUNT(*) > 1` | Aggregates can't go in `WHERE`. Use `HAVING`. |
| Using `COUNT(column)` when you meant to count rows | `COUNT(column)` skips NULLs; use `COUNT(*)` to count rows. |
| `100 * a / b` gives 0 | Integer division. Use `100.0 * a / b`. |
| Selecting a column that is neither grouped nor aggregated | Add it to `GROUP BY` or wrap it in an aggregate. |

## 6. Exercises

1. How many curated variants are there for each `consequence`? Most common first.
2. How many genes have each `locus_type_id`? Show only types with at least 500 genes.
3. For each chromosome, find the earliest approval date of a gene on it. Natural chromosome order is not needed yet.
4. How many genes encode more than one UniProt protein? *(Hint: group `gene_proteins` by `hgnc_id`, keep groups with `COUNT(*) > 1`, then count those groups by wrapping the query: `SELECT COUNT(*) FROM ( ... )`.)*

<details>
<summary>Solutions</summary>

```sql
SELECT consequence, COUNT(*) AS n
FROM clinical_variants
GROUP BY consequence
ORDER BY n DESC;
```

<!-- result -->
Output:

| consequence | n |
|---|---|
| missense_variant | 16 |
| splice_variant | 2 |
| intron_variant | 2 |
| upstream_gene_variant | 1 |
| stop_gained | 1 |
| inframe_deletion | 1 |

*6 rows.*
<!-- /result -->

```sql
SELECT locus_type_id, COUNT(*) AS n_genes
FROM genes
GROUP BY locus_type_id
HAVING COUNT(*) >= 500
ORDER BY n_genes DESC;
```

<!-- result -->
Output:

| locus_type_id | n_genes |
|---|---|
| 1 | 19300 |
| 3 | 14459 |
| 2 | 7291 |
| 13 | 1912 |
| 15 | 591 |
| 19 | 568 |

*6 rows.*
<!-- /result -->

```sql
SELECT chromosome, MIN(date_approved) AS earliest
FROM genes
GROUP BY chromosome;
```

<!-- result -->
Output:

| chromosome | earliest |
|---|---|
| NULL | 1995-05-17 |
| 1 | 1986-01-01 |
| 10 | 1986-01-01 |
| 11 | 1986-01-01 |
| 12 | 1986-01-01 |
| 13 | 1986-01-01 |
| 14 | 1986-01-01 |
| 15 | 1986-01-01 |
| 16 | 1986-01-01 |
| 17 | 1986-01-01 |

*26 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT COUNT(*) AS genes_with_several_proteins
FROM (
    SELECT hgnc_id
    FROM gene_proteins
    GROUP BY hgnc_id
    HAVING COUNT(*) > 1
);
```

<!-- result -->
Output:

| genes_with_several_proteins |
|---|
| 57 |

*1 row.*
<!-- /result -->

</details>

In one line: `GROUP BY` sorts rows into buckets, an aggregate summarises each bucket, and `HAVING` drops buckets you don't want. `WHERE` filters before grouping and `HAVING` filters after.
