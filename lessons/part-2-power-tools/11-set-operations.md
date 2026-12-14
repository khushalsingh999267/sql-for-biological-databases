# Lesson 11: Set operations, comparing gene lists

> Part 2, Power Tools · Time: 20 min · Previous: [Lesson 10](10-window-functions.md) · Next: [Lesson 12, Creating tables](../part-3-building-databases/12-create-tables-and-constraints.md)

## 1. Why this matters

"Which genes are in both my RNA-seq hits and the GWAS list?" "Which are in mine but not yours?" I get asked some version of this every few weeks. Set operations answer it directly. They work like Venn diagrams.

| Operator | Venn diagram | Returns |
|---|---|---|
| `UNION` | A ∪ B | rows in A or B (duplicates removed) |
| `UNION ALL` | A + B | rows in A or B (duplicates kept, faster) |
| `INTERSECT` | A ∩ B | rows in both A and B |
| `EXCEPT` | A − B | rows in A that are not in B (`MINUS` in Oracle) |

Rules: both queries must return the same number of columns with compatible types. Column names come from the first query. `ORDER BY` goes once, at the very end.

## 2. Setting up two gene lists

Two real gene groups will stand in for experiment results: the Fanconi anaemia genes (DNA repair) and the BRCA1 complexes. Their sizes first:

```sql
SELECT gg.group_name, COUNT(*) AS n
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
WHERE gg.group_name IN ('FA complementation groups', 'BRCA1 A complex',
                        'BRCA1 B complex', 'BRCA1 C complex')
GROUP BY gg.group_name;
```

<!-- result -->
Output:

| group_name | n |
|---|---|
| BRCA1 A complex | 6 |
| BRCA1 B complex | 4 |
| BRCA1 C complex | 5 |
| FA complementation groups | 22 |

*4 rows.*
<!-- /result -->

## 3. Worked examples

### a. `UNION`, everything in either list

```sql
SELECT g.symbol
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE gg.group_name = 'BRCA1 A complex'
UNION
SELECT g.symbol
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE gg.group_name = 'BRCA1 B complex'
ORDER BY symbol;
```

<!-- result -->
Output:

| symbol |
|---|
| ABRAXAS1 |
| BABAM1 |
| BABAM2 |
| BARD1 |
| BRCA1 |
| BRCC3 |
| BRIP1 |
| TOPBP1 |
| UIMC1 |

*9 rows.*
<!-- /result -->

That repetition is ugly. A CTE that maps group names to symbols makes set operations clean:

### b. `INTERSECT`, genes in both lists

```sql
WITH members AS (
    SELECT gg.group_name, g.symbol
    FROM genes AS g
    JOIN gene_group_members AS m  ON g.hgnc_id = m.hgnc_id
    JOIN gene_groups        AS gg ON m.group_id = gg.group_id
)
SELECT symbol FROM members WHERE group_name = 'FA complementation groups'
INTERSECT
SELECT symbol FROM members WHERE group_name LIKE 'BRCA1 % complex'
ORDER BY symbol;
```

<!-- result -->
Output:

| symbol |
|---|
| BRCA1 |
| BRIP1 |

*2 rows.*
<!-- /result -->

These genes are both Fanconi anaemia genes and part of a BRCA1 complex: the biological overlap between the two pathways.

### c. `EXCEPT`, in one list but not the other

Fanconi anaemia genes that are not in any BRCA1 complex:

```sql
WITH members AS (
    SELECT gg.group_name, g.symbol
    FROM genes AS g
    JOIN gene_group_members AS m  ON g.hgnc_id = m.hgnc_id
    JOIN gene_groups        AS gg ON m.group_id = gg.group_id
)
SELECT symbol FROM members WHERE group_name = 'FA complementation groups'
EXCEPT
SELECT symbol FROM members WHERE group_name LIKE 'BRCA1 % complex'
ORDER BY symbol;
```

<!-- result -->
Output:

| symbol |
|---|
| BRCA2 |
| ERCC4 |
| FANCA |
| FANCB |
| FANCC |
| FANCD2 |
| FANCE |
| FANCF |
| FANCG |
| FANCI |

*20 rows; first 10 shown.*
<!-- /result -->

### d. Compare *your own* list to the database

Paste a list straight into the query with `VALUES`. Which of these symbols are not current approved HGNC symbols? (A typical check before running an enrichment analysis.)

```sql
WITH my_list(symbol) AS (
    VALUES ('TP53'), ('BRCA1'), ('MLL'), ('SEPT7'), ('EGFR'), ('C10orf2'), ('KRAS')
)
SELECT symbol FROM my_list
EXCEPT
SELECT symbol FROM genes;
```

<!-- result -->
Output:

| symbol |
|---|
| C10orf2 |
| MLL |
| SEPT7 |

*3 rows.*
<!-- /result -->

Combine with Lesson 08's resolver to fix them automatically.

### e. `UNION ALL` for stacking reports

`UNION ALL` keeps duplicates and doesn't sort, so it's the right choice for stacking different summaries into one table:

```sql
SELECT 'genes'           AS what, COUNT(*) AS n FROM genes
UNION ALL
SELECT 'aliases',                 COUNT(*)      FROM gene_aliases
UNION ALL
SELECT 'previous symbols',        COUNT(*)      FROM gene_previous_symbols
UNION ALL
SELECT 'gene groups',             COUNT(*)      FROM gene_groups
UNION ALL
SELECT 'proteins',                COUNT(*)      FROM gene_proteins
UNION ALL
SELECT 'curated variants',        COUNT(*)      FROM clinical_variants;
```

<!-- result -->
Output:

| what | n |
|---|---|
| genes | 45632 |
| aliases | 44884 |
| previous symbols | 15901 |
| gene groups | 2347 |
| proteins | 20379 |
| curated variants | 23 |

*6 rows.*
<!-- /result -->

## 4. Set operations vs joins

| Question | Tool |
|---|---|
| "Which values appear in both / one list?" | `INTERSECT` / `EXCEPT` |
| "Show me columns from both tables for matched rows" | `JOIN` |
| "Rows with no match, plus other columns" | `LEFT JOIN ... IS NULL` or `NOT EXISTS` |

## 5. Exercises

1. Which genes are in both "Cyclin dependent kinases" and any group whose name contains "CDK"? (First look up which groups match `LIKE '%CDK%'` in `gene_groups`.)
2. Find symbols that are used as an alias by one gene and are also another gene's approved symbol (a dangerous kind of ambiguity!). Count them.
3. Stack two queries with `UNION ALL` to show the number of germline and somatic variants as two rows.

<details>
<summary>Solutions</summary>

```sql
SELECT group_id, group_name
FROM gene_groups
WHERE group_name LIKE '%CDK%';
```

<!-- result -->
Output:

| group_id | group_name |
|---|---|
| 1744 | CDK activating kinase complex |

*1 row.*
<!-- /result -->

```sql
WITH members AS (
    SELECT gg.group_name, g.symbol
    FROM genes AS g
    JOIN gene_group_members AS m  ON g.hgnc_id = m.hgnc_id
    JOIN gene_groups        AS gg ON m.group_id = gg.group_id
)
SELECT symbol FROM members WHERE group_name = 'Cyclin dependent kinases'
INTERSECT
SELECT symbol FROM members WHERE group_name LIKE '%CDK%'
ORDER BY symbol;
```

<!-- result -->
Output:

| symbol |
|---|
| CDK7 |

*1 row.*
<!-- /result -->

```sql
SELECT COUNT(*) AS aliases_that_are_also_symbols
FROM (
    SELECT alias_symbol FROM gene_aliases
    INTERSECT
    SELECT symbol FROM genes
);
```

<!-- result -->
Output:

| aliases_that_are_also_symbols |
|---|
| 477 |

*1 row.*
<!-- /result -->

```sql
SELECT 'germline' AS origin, COUNT(*) AS n FROM clinical_variants WHERE origin = 'germline'
UNION ALL
SELECT 'somatic', COUNT(*) FROM clinical_variants WHERE origin = 'somatic';
```

<!-- result -->
Output:

| origin | n |
|---|---|
| germline | 21 |
| somatic | 2 |

*2 rows.*
<!-- /result -->

</details>

In one line: `UNION`, `INTERSECT` and `EXCEPT` compare query results like a Venn diagram. Use them to compare gene lists and to check your symbols before an analysis.
