# Lesson 08: Subqueries and CTEs (`WITH`)

> Part 2, Power Tools · Time: 35 min · Previous: [Lesson 07](07-case-and-null-handling.md) · Next: [Lesson 09, Text and date functions](09-text-and-date-functions.md)

## 1. Why this matters

Some questions take two steps. "Genes in the largest gene family" means you first find the largest family, then list its genes. A subquery is a query inside another query. A CTE (common table expression, written with `WITH`) is a subquery with a name. I prefer CTEs for anything longer than a few lines because the query then reads top to bottom.

## 2. Subqueries

### a. A single value (scalar subquery)

Which chromosomes have more genes than the average chromosome?

```sql
SELECT chromosome, COUNT(*) AS n_genes
FROM genes
WHERE chromosome IS NOT NULL
GROUP BY chromosome
HAVING COUNT(*) > (
    SELECT COUNT(*) * 1.0 / COUNT(DISTINCT chromosome)
    FROM genes
    WHERE chromosome IS NOT NULL
)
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

*12 rows; first 10 shown.*
<!-- /result -->

### b. A list of values (`IN (subquery)`)

Every gene that shares a gene group with `BRCA1`:

```sql
SELECT DISTINCT g.symbol
FROM genes AS g
JOIN gene_group_members AS m ON g.hgnc_id = m.hgnc_id
WHERE m.group_id IN (
    SELECT m2.group_id
    FROM gene_group_members AS m2
    JOIN genes AS g2 ON m2.hgnc_id = g2.hgnc_id
    WHERE g2.symbol = 'BRCA1'
)
  AND g.symbol LIKE 'BR%'
ORDER BY g.symbol;
```

<!-- result -->
Output:

| symbol |
|---|
| BRAP |
| BRCA1 |
| BRCA2 |
| BRCC3 |
| BRIP1 |

*5 rows.*
<!-- /result -->

### c. Existence checks (`EXISTS` / `NOT EXISTS`)

`EXISTS` is true if the subquery returns at least one row. It reads naturally: "genes for which a curated variant exists".

```sql
SELECT g.symbol, g.location
FROM genes AS g
WHERE EXISTS (
    SELECT 1
    FROM clinical_variants AS v
    WHERE v.hgnc_id = g.hgnc_id
)
ORDER BY g.symbol;
```

<!-- result -->
Output:

| symbol | location |
|---|---|
| ABCG2 | 4q22.1 |
| ACTN3 | 11q13.2 |
| ALDH2 | 12q24.12 |
| APOE | 19q13.32 |
| BRAF | 7q34 |
| CFTR | 7q31.2 |
| CYP2C19 | 10q23.33 |
| CYP2C9 | 10q23.33 |
| CYP2D6 | 22q13.2 |
| F5 | 1q24.2 |

*20 rows; first 10 shown.*
<!-- /result -->

The subquery refers to `g` from the outer query; this is a correlated subquery (it runs once per outer row, conceptually).

`NOT EXISTS` is the safest way to find what's missing. Members of the "Cyclin dependent kinases" group that have no EC number recorded:

```sql
SELECT g.symbol, g.name
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id  = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE gg.group_name = 'Cyclin dependent kinases'
  AND NOT EXISTS (
      SELECT 1 FROM gene_enzymes AS e WHERE e.hgnc_id = g.hgnc_id
  );
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| CDK1 | cyclin dependent kinase 1 |
| CDK2 | cyclin dependent kinase 2 |
| CDK3 | cyclin dependent kinase 3 |
| CDK4 | cyclin dependent kinase 4 |
| CDK5 | cyclin dependent kinase 5 |
| CDK6 | cyclin dependent kinase 6 |
| CDK7 | cyclin dependent kinase 7 |
| CDK8 | cyclin dependent kinase 8 |
| CDK9 | cyclin dependent kinase 9 |
| CDK10 | cyclin dependent kinase 10 |

*21 rows; first 10 shown.*
<!-- /result -->

> `NOT IN` trap: `WHERE x NOT IN (subquery)` returns nothing at all if the subquery contains a single `NULL`. Prefer `NOT EXISTS`.

### d. A derived table (subquery in `FROM`)

Treat a query's result as a temporary table. Distribution of "how many aliases does a gene have":

```sql
SELECT n_aliases, COUNT(*) AS n_genes
FROM (
    SELECT g.hgnc_id, COUNT(a.alias_symbol) AS n_aliases
    FROM genes AS g
    LEFT JOIN gene_aliases AS a ON g.hgnc_id = a.hgnc_id
    GROUP BY g.hgnc_id
) AS per_gene
GROUP BY n_aliases
ORDER BY n_aliases
LIMIT 8;
```

<!-- result -->
Output:

| n_aliases | n_genes |
|---|---|
| 0 | 22943 |
| 1 | 11622 |
| 2 | 5358 |
| 3 | 2883 |
| 4 | 1482 |
| 5 | 718 |
| 6 | 330 |
| 7 | 153 |

*8 rows.*
<!-- /result -->

## 3. CTEs: name your steps with `WITH`

The same idea, but each step gets a name and is written before the main query. Nothing is stored; it just makes the logic readable.

```sql norun
WITH step_one AS (
    SELECT ...
),
step_two AS (
    SELECT ... FROM step_one ...
)
SELECT ... FROM step_two;
```

### a. A small analysis pipeline

*"For each of the 5 largest gene groups, what share of members are protein-coding?"*

```sql
WITH group_sizes AS (               -- step 1: size of each group
    SELECT group_id, COUNT(*) AS n_members
    FROM gene_group_members
    GROUP BY group_id
),
top_groups AS (                     -- step 2: keep the 5 largest
    SELECT group_id, n_members
    FROM group_sizes
    ORDER BY n_members DESC
    LIMIT 5
)
SELECT gg.group_name,               -- step 3: describe them
       t.n_members,
       SUM(CASE WHEN lt.locus_group = 'protein-coding gene' THEN 1 ELSE 0 END) AS protein_coding
FROM top_groups AS t
JOIN gene_groups        AS gg ON t.group_id  = gg.group_id
JOIN gene_group_members AS m  ON t.group_id  = m.group_id
JOIN genes              AS g  ON m.hgnc_id   = g.hgnc_id
JOIN locus_types        AS lt ON g.locus_type_id = lt.locus_type_id
GROUP BY gg.group_name, t.n_members
ORDER BY t.n_members DESC;
```

<!-- result -->
Output:

| group_name | n_members | protein_coding |
|---|---|---|
| Antisense RNAs | 3182 | 0 |
| Long independently transcribed non-coding RNAs | 2397 | 0 |
| MicroRNAs | 1465 | 0 |
| MicroRNA protein coding host genes | 850 | 848 |
| Zinc fingers C2H2-type | 784 | 763 |

*5 rows.*
<!-- /result -->

### b. A gene-symbol "resolver"

A real bioinformatics chore: you receive a gene list from an old paper. Some symbols are current, some outdated, some aliases. Resolve them all to current HGNC symbols in one query.

```sql
WITH input(query) AS (                       -- your list, as an inline table
    VALUES ('TP53'), ('MLL'), ('GBA'), ('SEPT7'), ('FANCS'), ('NOTAGENE')
),
matches AS (
    SELECT i.query, g.symbol, 'approved symbol' AS matched_as
    FROM input AS i JOIN genes AS g ON g.symbol = i.query
    UNION ALL
    SELECT i.query, g.symbol, 'previous symbol'
    FROM input AS i
    JOIN gene_previous_symbols AS p ON p.previous_symbol = i.query
    JOIN genes AS g ON g.hgnc_id = p.hgnc_id
    UNION ALL
    SELECT i.query, g.symbol, 'alias'
    FROM input AS i
    JOIN gene_aliases AS a ON a.alias_symbol = i.query
    JOIN genes AS g ON g.hgnc_id = a.hgnc_id
)
SELECT i.query,
       COALESCE(m.symbol, '-- not found --') AS current_symbol,
       m.matched_as
FROM input AS i
LEFT JOIN matches AS m ON m.query = i.query;
```

<!-- result -->
Output:

| query | current_symbol | matched_as |
|---|---|---|
| TP53 | TP53 | approved symbol |
| MLL | KMT2A | previous symbol |
| GBA | GBA1 | previous symbol |
| SEPT7 | SEPTIN7 | previous symbol |
| FANCS | BRCA1 | alias |
| NOTAGENE | -- not found -- | NULL |

*6 rows.*
<!-- /result -->

(`UNION ALL` stacks query results on top of each other; see [Lesson 11](11-set-operations.md).) Tools like HGNC's *Multi-Symbol Checker* do exactly this behind the scenes.

### c. Recursive CTEs (preview)

A CTE can refer to itself, which is how SQL walks hierarchies like ontologies (GO terms, disease trees). A tiny example that generates numbers 1 to 5:

```sql
WITH RECURSIVE n(x) AS (
    SELECT 1
    UNION ALL
    SELECT x + 1 FROM n WHERE x < 5
)
SELECT x FROM n;
```

<!-- result -->
Output:

| x |
|---|
| 1 |
| 2 |
| 3 |
| 4 |
| 5 |

*5 rows.*
<!-- /result -->

## 4. Subquery or CTE or join?

1. A join is usually the clearest when you want columns from both tables.
2. `EXISTS` / `NOT EXISTS` when you only need to know *whether* a match exists.
3. A CTE when the logic has two or more steps, or you'd otherwise nest subqueries more than one level deep.

## 5. Exercises

1. Which genes have more aliases than `TP53`? Show the top 5 by alias count.
2. Using `NOT EXISTS`, count protein-coding genes on chromosome 21 that belong to no gene group.
3. Write a CTE that finds the chromosome with the most curated variants, then lists those variants.

<details>
<summary>Solutions</summary>

```sql
SELECT g.symbol, COUNT(*) AS n_aliases
FROM genes AS g
JOIN gene_aliases AS a ON g.hgnc_id = a.hgnc_id
GROUP BY g.hgnc_id, g.symbol
HAVING COUNT(*) > (
    SELECT COUNT(*)
    FROM gene_aliases AS a2
    JOIN genes AS g2 ON a2.hgnc_id = g2.hgnc_id
    WHERE g2.symbol = 'TP53'
)
ORDER BY n_aliases DESC
LIMIT 5;
```

<!-- result -->
Output:

| symbol | n_aliases |
|---|---|
| EPCAM | 22 |
| CXCL8 | 17 |
| SPAG9 | 17 |
| ILF3 | 15 |
| CDKN2A | 14 |

*5 rows.*
<!-- /result -->

```sql
SELECT COUNT(*) AS ungrouped_coding_chr21
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
WHERE g.chromosome = '21'
  AND lt.locus_group = 'protein-coding gene'
  AND NOT EXISTS (
      SELECT 1 FROM gene_group_members AS m WHERE m.hgnc_id = g.hgnc_id
  );
```

<!-- result -->
Output:

| ungrouped_coding_chr21 |
|---|
| 30 |

*1 row.*
<!-- /result -->

```sql
WITH per_chrom AS (
    SELECT g.chromosome, COUNT(*) AS n
    FROM clinical_variants AS v
    JOIN genes AS g ON v.hgnc_id = g.hgnc_id
    GROUP BY g.chromosome
),
top_chrom AS (
    SELECT chromosome FROM per_chrom ORDER BY n DESC, chromosome LIMIT 1  -- tie-break so the answer is stable
)
SELECT g.chromosome, g.symbol, v.rsid, v.legacy_name
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id
WHERE g.chromosome = (SELECT chromosome FROM top_chrom);
```

<!-- result -->
Output:

| chromosome | symbol | rsid | legacy_name |
|---|---|---|---|
| 12 | PAH | rs5030858 | R408W |
| 12 | SLCO1B1 | rs4149056 | SLCO1B1*5 |
| 12 | ALDH2 | rs671 | ALDH2*2 (E487K) |
| 12 | KRAS | rs121913529 | G12D |

*4 rows.*
<!-- /result -->

</details>

In one line: a subquery answers a small question inside a bigger one. A CTE gives each step a name, which makes long queries much easier to read.
