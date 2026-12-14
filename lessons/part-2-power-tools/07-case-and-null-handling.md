# Lesson 07: `CASE` expressions and handling `NULL`

> Part 2, Power Tools · Time: 25 min · Previous: [Lesson 06](../part-1-the-vital-few/06-anatomy-of-a-query.md) · Next: [Lesson 08, Subqueries and CTEs](08-subqueries-and-ctes.md)

## 1. Why this matters

The categories in a database rarely match the question you're asking. You want "coding vs non-coding", and the database gives you 23 locus types. You want "unknown" printed, and it gives you a blank. `CASE` is SQL's if/else. `COALESCE` fills in missing values.

## 2. `CASE`: if / else inside a query

```sql norun
CASE
    WHEN condition_1 THEN result_1
    WHEN condition_2 THEN result_2
    ELSE fallback_result          -- optional; without it you get NULL
END
```

Conditions are checked top to bottom; the first true one wins.

### a. Relabel categories

Group the four HGNC locus groups into a simpler two-way split:

```sql
SELECT CASE
           WHEN lt.locus_group = 'protein-coding gene' THEN 'coding'
           ELSE 'non-coding / other'
       END AS gene_class,
       COUNT(*) AS n_genes
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
GROUP BY gene_class;
```

<!-- result -->
Output:

| gene_class | n_genes |
|---|---|
| coding | 19300 |
| non-coding / other | 26332 |

*2 rows.*
<!-- /result -->

### b. Derive a new attribute from text

The cytogenetic location tells you the chromosome arm: `p` (short arm) or `q` (long arm). `instr(text, 'p')` returns the position of `p`, or 0 if absent.

```sql
SELECT symbol,
       location,
       CASE
           WHEN location LIKE '%cen%'  THEN 'centromere'
           WHEN instr(location, 'p') > 0 THEN 'p arm (short)'
           WHEN instr(location, 'q') > 0 THEN 'q arm (long)'
           ELSE 'unknown'
       END AS arm
FROM genes
WHERE symbol IN ('TP53', 'BRCA1', 'CFTR', 'HBB', 'DMD', 'MT-CO1');
```

<!-- result -->
Output:

| symbol | location | arm |
|---|---|---|
| BRCA1 | 17q21.31 | q arm (long) |
| CFTR | 7q31.2 | q arm (long) |
| DMD | Xp21.2-p21.1 | p arm (short) |
| HBB | 11p15.4 | p arm (short) |
| MT-CO1 | mitochondria | unknown |
| TP53 | 17p13.1 | p arm (short) |

*6 rows.*
<!-- /result -->

### c. Conditional counting (pivoting)

`CASE` inside `SUM()` counts several categories side by side, one column each. This "pivot" is one of the most useful SQL tricks for building summary tables.

```sql
SELECT g.chromosome,
       SUM(CASE WHEN lt.locus_group = 'protein-coding gene' THEN 1 ELSE 0 END) AS coding,
       SUM(CASE WHEN lt.locus_group = 'non-coding RNA'      THEN 1 ELSE 0 END) AS ncrna,
       SUM(CASE WHEN lt.locus_group = 'pseudogene'          THEN 1 ELSE 0 END) AS pseudogenes,
       COUNT(*) AS total
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
JOIN chromosomes AS c  ON g.chromosome    = c.chromosome
GROUP BY g.chromosome
ORDER BY c.sort_order;
```

<!-- result -->
Output:

| chromosome | coding | ncrna | pseudogenes | total |
|---|---|---|---|---|
| 1 | 2003 | 995 | 1261 | 4301 |
| 2 | 1212 | 635 | 1121 | 3065 |
| 3 | 1035 | 556 | 967 | 2585 |
| 4 | 741 | 582 | 692 | 2025 |
| 5 | 814 | 708 | 667 | 2263 |
| 6 | 1008 | 849 | 834 | 2723 |
| 7 | 891 | 452 | 774 | 2242 |
| 8 | 681 | 386 | 571 | 1661 |
| 9 | 748 | 326 | 646 | 1743 |
| 10 | 714 | 389 | 625 | 1747 |

*25 rows; first 10 shown.*
<!-- /result -->

### d. Custom sort order

Sort variants by how clinically important their category is, not alphabetically:

```sql
SELECT rsid, legacy_name, clinical_significance
FROM clinical_variants
ORDER BY CASE clinical_significance
             WHEN 'pathogenic'    THEN 1
             WHEN 'risk factor'   THEN 2
             WHEN 'drug response' THEN 3
             ELSE 4
         END,
         rsid
LIMIT 10;
```

<!-- result -->
Output:

| rsid | legacy_name | clinical_significance |
|---|---|---|
| rs113488022 | V600E | pathogenic |
| rs113993960 | F508del | pathogenic |
| rs121913529 | G12D | pathogenic |
| rs1800562 | C282Y | pathogenic |
| rs334 | HbS (E6V) | pathogenic |
| rs5030858 | R408W | pathogenic |
| rs75527207 | G551D | pathogenic |
| rs76763715 | N370S | pathogenic |
| rs1801133 | C677T | risk factor |
| rs2231142 | Q141K | risk factor |

*10 rows.*
<!-- /result -->

(This is the "simple" form `CASE column WHEN value THEN ...`, handy when every test is an equality.)

## 3. `NULL` in depth

### a. Three-valued logic

Any comparison with `NULL` gives `NULL` ("unknown"), and `WHERE` only keeps rows that are `TRUE`. So `NULL` rows quietly disappear from both a condition and its opposite:

```sql
SELECT
    (SELECT COUNT(*) FROM genes)                               AS all_genes,
    (SELECT COUNT(*) FROM genes WHERE chromosome =  'X')       AS on_x,
    (SELECT COUNT(*) FROM genes WHERE chromosome <> 'X')       AS not_on_x,
    (SELECT COUNT(*) FROM genes WHERE chromosome IS NULL)      AS unplaced;
```

<!-- result -->
Output:

| all_genes | on_x | not_on_x | unplaced |
|---|---|---|---|
| 45632 | 1967 | 43629 | 36 |

*1 row.*
<!-- /result -->

`on_x + not_on_x` is smaller than `all_genes`: the unplaced genes are in neither.

### b. `COALESCE`: first non-NULL value

`COALESCE(a, b, c)` returns the first argument that is not `NULL`. Perfect for defaults:

```sql
SELECT symbol,
       COALESCE(chromosome, 'unplaced')         AS chromosome,
       COALESCE(mane_select_refseq, '(none)')   AS mane_transcript
FROM genes
WHERE symbol IN ('TP53', 'XIST', 'GSE1-AS1', 'LGTN');
```

<!-- result -->
Output:

| symbol | chromosome | mane_transcript |
|---|---|---|
| GSE1-AS1 | unplaced | (none) |
| LGTN | unplaced | (none) |
| TP53 | 17 | NM_000546.6 |
| XIST | X | (none) |

*4 rows.*
<!-- /result -->

### c. `NULLIF`: turn a value into `NULL`

`NULLIF(a, b)` returns `NULL` when `a = b`. The classic use is avoiding division by zero:

```sql
SELECT g.chromosome,
       COUNT(e.ec_number)                                    AS enzyme_annotations,
       COUNT(*)                                              AS genes,
       ROUND(1.0 * COUNT(e.ec_number) / NULLIF(COUNT(*), 0), 3) AS ratio
FROM genes AS g
LEFT JOIN gene_enzymes AS e ON g.hgnc_id = e.hgnc_id
WHERE g.chromosome IN ('1', 'MT', 'Y')
GROUP BY g.chromosome;
```

<!-- result -->
Output:

| chromosome | enzyme_annotations | genes | ratio |
|---|---|---|---|
| 1 | 237 | 4319 | 0.06 |
| MT | 7 | 56 | 0.12 |
| Y | 1 | 483 | 0.0 |

*3 rows.*
<!-- /result -->

### d. `NULL` and aggregates

Aggregates (`COUNT(col)`, `SUM`, `AVG`, `MIN`, `MAX`) ignore `NULL`. `COUNT(*)` counts rows regardless. That difference is a fast way to measure completeness, the first thing to check in any new dataset:

```sql
SELECT COUNT(*)                         AS genes,
       COUNT(entrez_id)                 AS has_entrez,
       COUNT(ensembl_gene_id)           AS has_ensembl,
       COUNT(mane_select_refseq)        AS has_mane,
       ROUND(100.0 * COUNT(mane_select_refseq) / COUNT(*), 1) AS pct_mane
FROM genes;
```

<!-- result -->
Output:

| genes | has_entrez | has_ensembl | has_mane | pct_mane |
|---|---|---|---|---|
| 45632 | 44633 | 42973 | 19246 | 42.2 |

*1 row.*
<!-- /result -->

## 4. Common mistakes

| Mistake | Fix |
|---|---|
| Forgetting `END` | Every `CASE` needs `END`. |
| Overlapping `WHEN`s in the wrong order | Put the most specific condition first. |
| `WHERE col <> 'x'` expecting to include NULLs | Add `OR col IS NULL`. |
| Treating `''` (empty text) as `NULL` | They are different. Check for both if the source is messy: `COALESCE(NULLIF(col, ''), 'missing')`. |

## 5. Exercises

1. Label each curated variant as `'actionable'` if it is pathogenic or drug response, otherwise `'informational'`. Count each label.
2. For each locus group, count how many genes do and don't have an Ensembl ID (two columns, using `CASE`).
3. List the 5 genes on chromosome 22 with the earliest approval date, showing `'not recorded'` when the date is missing, and sorting those last.

<details>
<summary>Solutions</summary>

```sql
SELECT CASE
           WHEN clinical_significance IN ('pathogenic', 'drug response') THEN 'actionable'
           ELSE 'informational'
       END AS label,
       COUNT(*) AS n
FROM clinical_variants
GROUP BY label;
```

<!-- result -->
Output:

| label | n |
|---|---|
| actionable | 15 |
| informational | 8 |

*2 rows.*
<!-- /result -->

```sql
SELECT lt.locus_group,
       SUM(CASE WHEN g.ensembl_gene_id IS NOT NULL THEN 1 ELSE 0 END) AS with_ensembl,
       SUM(CASE WHEN g.ensembl_gene_id IS NULL     THEN 1 ELSE 0 END) AS without_ensembl
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
GROUP BY lt.locus_group;
```

<!-- result -->
Output:

| locus_group | with_ensembl | without_ensembl |
|---|---|---|
| non-coding RNA | 9480 | 1149 |
| other | 678 | 325 |
| protein-coding gene | 19257 | 43 |
| pseudogene | 13558 | 1142 |

*4 rows.*
<!-- /result -->

```sql
SELECT symbol, COALESCE(date_approved, 'not recorded') AS approved
FROM genes
WHERE chromosome = '22'
ORDER BY date_approved IS NULL, date_approved
LIMIT 5;
```

<!-- result -->
Output:

| symbol | approved |
|---|---|
| ACO2 | 1986-01-01 |
| ADSL | 1986-01-01 |
| GGT1 | 1986-01-01 |
| IGLC6 | 1986-01-01 |
| ARSA | 1986-01-01 |

*5 rows.*
<!-- /result -->

</details>

In one line: use `CASE` for if/else logic in columns, sorting and pivots. `NULL` means unknown, so test it with `IS NULL` and replace it with `COALESCE`. It won't match `=` or `<>`.
