# Lesson 10: Window functions, ranking and running totals

> Part 2, Power Tools · Time: 35 min · Previous: [Lesson 09](09-text-and-date-functions.md) · Next: [Lesson 11, Set operations](11-set-operations.md)

## 1. Why this matters

`GROUP BY` collapses rows. You get one row per chromosome and the individual genes are gone. A window function calculates across a group of rows and keeps every row. Questions it handles well:

1. "The 3 newest genes on each chromosome" (top-N per group)
2. "Each chromosome's gene count and its share of the total" (row + group in one view)
3. "The cumulative number of approved genes, year by year" (running totals)

Window functions need SQLite 3.25 or newer (released 2018). PostgreSQL, MySQL 8 and BigQuery have them too. They took me the longest to get comfortable with, and they're also the feature I'd least want to give up.

## 2. The idea

```sql norun
function_name(...) OVER (
    PARTITION BY column     -- optional: restart for each group
    ORDER BY column         -- optional: the order within each group
)
```

1. `PARTITION BY` is like `GROUP BY`, except rows are not collapsed.
2. `OVER ()` with nothing inside means "the whole result is one window".

## 3. Worked examples

### a. An aggregate that keeps every row

Each curated variant, plus how many variants its significance category has:

```sql
SELECT rsid,
       legacy_name,
       clinical_significance,
       COUNT(*) OVER (PARTITION BY clinical_significance) AS n_in_category
FROM clinical_variants
ORDER BY clinical_significance, rsid
LIMIT 10;
```

<!-- result -->
Output:

| rsid | legacy_name | clinical_significance | n_in_category |
|---|---|---|---|
| rs1057910 | CYP2C9*3 | drug response | 7 |
| rs1799853 | CYP2C9*2 | drug response | 7 |
| rs3892097 | CYP2D6*4 | drug response | 7 |
| rs4149056 | SLCO1B1*5 | drug response | 7 |
| rs4244285 | CYP2C19*2 | drug response | 7 |
| rs671 | ALDH2*2 (E487K) | drug response | 7 |
| rs9923231 | VKORC1 -1639G>A | drug response | 7 |
| rs113488022 | V600E | pathogenic | 8 |
| rs113993960 | F508del | pathogenic | 8 |
| rs121913529 | G12D | pathogenic | 8 |

*10 rows.*
<!-- /result -->

### b. Share of the total

Group first, then use a window over the grouped rows to divide by the grand total, with no subquery needed:

```sql
SELECT chromosome,
       COUNT(*)                                                AS n_genes,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)      AS pct_of_genome
FROM genes
GROUP BY chromosome
ORDER BY n_genes DESC
LIMIT 5;
```

<!-- result -->
Output:

| chromosome | n_genes | pct_of_genome |
|---|---|---|
| 1 | 4301 | 9.43 |
| 2 | 3065 | 6.72 |
| 6 | 2723 | 5.97 |
| 3 | 2585 | 5.66 |
| 11 | 2564 | 5.62 |

*5 rows.*
<!-- /result -->

`SUM(COUNT(*)) OVER ()` reads: "sum the per-chromosome counts across all rows of the result".

### c. Ranking functions

| Function | Ties get... | Sequence example |
|---|---|---|
| `ROW_NUMBER()` | different numbers | 1, 2, 3, 4 |
| `RANK()` | the same number, then a gap | 1, 2, 2, 4 |
| `DENSE_RANK()` | the same number, no gap | 1, 2, 2, 3 |

Rank the largest gene groups:

```sql
SELECT gg.group_name,
       COUNT(*) AS n_members,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS size_rank
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
GROUP BY gg.group_id, gg.group_name
ORDER BY size_rank
LIMIT 8;
```

<!-- result -->
Output:

| group_name | n_members | size_rank |
|---|---|---|
| Antisense RNAs | 3182 | 1 |
| Long independently transcribed non-coding RNAs | 2397 | 2 |
| MicroRNAs | 1465 | 3 |
| MicroRNA protein coding host genes | 850 | 4 |
| Zinc fingers C2H2-type | 784 | 5 |
| Divergent transcripts | 778 | 6 |
| Long non-coding RNAs with non-systematic symbols | 540 | 7 |
| Cytoplasmic transfer RNAs | 428 | 8 |

*8 rows.*
<!-- /result -->

### d. Top N per group

The two most recently approved protein-coding genes on each of the first five chromosomes. Number the rows within each chromosome, then keep numbers 1 and 2:

```sql
WITH ranked AS (
    SELECT g.chromosome,
           g.symbol,
           g.date_approved,
           ROW_NUMBER() OVER (
               PARTITION BY g.chromosome
               ORDER BY g.date_approved DESC, g.symbol
           ) AS rn
    FROM genes AS g
    JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
    WHERE lt.locus_group = 'protein-coding gene'
      AND g.date_approved IS NOT NULL
)
SELECT r.chromosome, r.rn, r.symbol, r.date_approved
FROM ranked AS r
JOIN chromosomes AS c ON r.chromosome = c.chromosome
WHERE r.rn <= 2
  AND c.sort_order <= 5
ORDER BY c.sort_order, r.rn;
```

<!-- result -->
Output:

| chromosome | rn | symbol | date_approved |
|---|---|---|---|
| 1 | 1 | C1orf202 | 2023-03-13 |
| 1 | 2 | LCE7A | 2021-10-15 |
| 2 | 1 | RNF228 | 2024-02-22 |
| 2 | 2 | ZNF892 | 2022-09-22 |
| 3 | 1 | STRIT1 | 2019-03-17 |
| 3 | 2 | PRR20G | 2018-05-02 |
| 4 | 1 | SCPPPQ1 | 2023-06-16 |
| 4 | 2 | MRFAP1L2 | 2023-03-15 |
| 5 | 1 | ZNF475 | 2023-05-26 |
| 5 | 2 | MSANTD5 | 2020-08-11 |

*10 rows.*
<!-- /result -->

You can't put `rn <= 2` in the inner `WHERE`, because window functions are computed at the `SELECT` step, after `WHERE` (remember [Lesson 06](../part-1-the-vital-few/06-anatomy-of-a-query.md)). Hence the CTE.

### e. Running totals

How fast has the human gene catalogue grown? Count approvals per year, then accumulate:

```sql
WITH per_year AS (
    SELECT CAST(strftime('%Y', date_approved) AS INTEGER) AS year,
           COUNT(*) AS approved
    FROM genes
    WHERE date_approved IS NOT NULL
    GROUP BY year
)
SELECT year,
       approved,
       SUM(approved) OVER (ORDER BY year) AS cumulative
FROM per_year
WHERE year BETWEEN 2015 AND 2024
ORDER BY year;
```

<!-- result -->
Output:

| year | approved | cumulative |
|---|---|---|
| 2015 | 744 | 744 |
| 2016 | 712 | 1456 |
| 2017 | 816 | 2272 |
| 2018 | 359 | 2631 |
| 2019 | 726 | 3357 |
| 2020 | 653 | 4010 |
| 2021 | 653 | 4663 |
| 2022 | 549 | 5212 |
| 2023 | 312 | 5524 |
| 2024 | 112 | 5636 |

*10 rows.*
<!-- /result -->

With `ORDER BY` inside `OVER`, `SUM` adds up all rows from the start up to the current one.

Careful: `WHERE` runs *before* window functions, so in the query above `cumulative` only starts counting at 2015. To get the true all-time running total, compute the window first and filter afterwards in an outer query:

```sql
WITH per_year AS (
    SELECT CAST(strftime('%Y', date_approved) AS INTEGER) AS year,
           COUNT(*) AS approved
    FROM genes
    WHERE date_approved IS NOT NULL
    GROUP BY year
),
running AS (
    SELECT year, approved, SUM(approved) OVER (ORDER BY year) AS cumulative
    FROM per_year
)
SELECT * FROM running
WHERE year BETWEEN 2015 AND 2024;
```

<!-- result -->
Output:

| year | approved | cumulative |
|---|---|---|
| 2015 | 744 | 38946 |
| 2016 | 712 | 39658 |
| 2017 | 816 | 40474 |
| 2018 | 359 | 40833 |
| 2019 | 726 | 41559 |
| 2020 | 653 | 42212 |
| 2021 | 653 | 42865 |
| 2022 | 549 | 43414 |
| 2023 | 312 | 43726 |
| 2024 | 112 | 43838 |

*10 rows.*
<!-- /result -->

### f. `LAG` and `LEAD`, compare with the previous row

Year-on-year change in approvals:

```sql
WITH per_year AS (
    SELECT CAST(strftime('%Y', date_approved) AS INTEGER) AS year,
           COUNT(*) AS approved
    FROM genes
    WHERE date_approved IS NOT NULL
    GROUP BY year
)
SELECT year,
       approved,
       LAG(approved) OVER (ORDER BY year)              AS previous_year,
       approved - LAG(approved) OVER (ORDER BY year)   AS change
FROM per_year
ORDER BY year DESC
LIMIT 6;
```

<!-- result -->
Output:

| year | approved | previous_year | change |
|---|---|---|---|
| 2026 | 724 | 914 | -190 |
| 2025 | 914 | 112 | 802 |
| 2024 | 112 | 312 | -200 |
| 2023 | 312 | 549 | -237 |
| 2022 | 549 | 653 | -104 |
| 2021 | 653 | 653 | 0 |

*6 rows.*
<!-- /result -->

`LAG(x)` looks one row back, `LEAD(x)` one row forward; `LAG(x, 2)` looks two rows back.

### g. `NTILE` for buckets

Split genes into 4 equal-sized groups (quartiles) by name length, a quick way to make bins for a histogram:

```sql
WITH binned AS (
    SELECT symbol, length(name) AS name_len,
           NTILE(4) OVER (ORDER BY length(name)) AS quartile
    FROM genes
)
SELECT quartile, MIN(name_len) AS shortest, MAX(name_len) AS longest, COUNT(*) AS n
FROM binned
GROUP BY quartile;
```

<!-- result -->
Output:

| quartile | shortest | longest | n |
|---|---|---|---|
| 1 | 5 | 22 | 11408 |
| 2 | 22 | 32 | 11408 |
| 3 | 32 | 41 | 11408 |
| 4 | 41 | 122 | 11408 |

*4 rows.*
<!-- /result -->

## 4. Exercises

1. For each clinical significance category, number its variants alphabetically by rsid (`ROW_NUMBER`).
2. For every gene group with at least 100 members, show its size and its `DENSE_RANK` by size. Show the top 5.
3. Find the gene with the longest name on each sex chromosome (X and Y).

<details>
<summary>Solutions</summary>

```sql
SELECT clinical_significance,
       ROW_NUMBER() OVER (PARTITION BY clinical_significance ORDER BY rsid) AS n,
       rsid
FROM clinical_variants
ORDER BY clinical_significance, n;
```

<!-- result -->
Output:

| clinical_significance | n | rsid |
|---|---|---|
| drug response | 1 | rs1057910 |
| drug response | 2 | rs1799853 |
| drug response | 3 | rs3892097 |
| drug response | 4 | rs4149056 |
| drug response | 5 | rs4244285 |
| drug response | 6 | rs671 |
| drug response | 7 | rs9923231 |
| pathogenic | 1 | rs113488022 |
| pathogenic | 2 | rs113993960 |
| pathogenic | 3 | rs121913529 |

*23 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT gg.group_name,
       COUNT(*) AS n_members,
       DENSE_RANK() OVER (ORDER BY COUNT(*) DESC) AS size_rank
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
GROUP BY gg.group_id, gg.group_name
HAVING COUNT(*) >= 100
ORDER BY size_rank
LIMIT 5;
```

<!-- result -->
Output:

| group_name | n_members | size_rank |
|---|---|---|
| Antisense RNAs | 3182 | 1 |
| Long independently transcribed non-coding RNAs | 2397 | 2 |
| MicroRNAs | 1465 | 3 |
| MicroRNA protein coding host genes | 850 | 4 |
| Zinc fingers C2H2-type | 784 | 5 |

*5 rows.*
<!-- /result -->

```sql
WITH ranked AS (
    SELECT chromosome, symbol, name,
           ROW_NUMBER() OVER (PARTITION BY chromosome
                              ORDER BY length(name) DESC, symbol) AS rn
    FROM genes
    WHERE chromosome IN ('X', 'Y')
)
SELECT chromosome, symbol, name
FROM ranked
WHERE rn = 1;
```

<!-- result -->
Output:

| chromosome | symbol | name |
|---|---|---|
| X | PAICSP7 | phosphoribosylaminoimidazole carboxylase, phosphoribosylaminoimidazole succinocarboxamide synthetase pseudogene 7 |
| Y | PCMTD1P1 | protein-L-isoaspartate (D-aspartate) O-methyltransferase domain containing 1 pseudogene 1 |

*2 rows.*
<!-- /result -->

</details>

In one line: a window function is an aggregate that keeps every row. For "top N per group", use `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)` inside a CTE and filter outside it.
