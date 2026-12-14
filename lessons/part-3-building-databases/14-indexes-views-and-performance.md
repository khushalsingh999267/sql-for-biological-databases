# Lesson 14: Indexes, views and query performance

> Part 3, Building Databases · Time: 30 min · Previous: [Lesson 13](13-insert-update-delete.md) · Next: [Lesson 15, Capstone](../part-4-capstone/15-capstone-research-questions.md)

## 1. Why this matters

With 45,000 genes everything here feels instant. dbSNP has over a billion variant IDs, and at that size a query without an index can take minutes. Indexes make lookups fast. Views save a query under a name so a whole lab uses the same definition.

## 2. Indexes: the book-index idea

Without an index, finding `symbol = 'TP53'` means reading every row: a full table scan. An index is a sorted lookup structure (a B-tree) that jumps straight to matching rows, like a book's index takes you straight to a page.

```sql norun
CREATE INDEX index_name ON table_name (column1 [, column2 ...]);
DROP INDEX index_name;
```

### a. Seeing what the database does: `EXPLAIN QUERY PLAN`

Prefix any query with `EXPLAIN QUERY PLAN` to see *how* SQLite will run it. Look for `SCAN` (reads every row) vs `SEARCH ... USING INDEX` (jumps to the rows).

Searching by `name`, which has no index:

```sql
EXPLAIN QUERY PLAN
SELECT * FROM genes WHERE name = 'tumor protein p53';
```

<!-- result -->
Output:

| detail |
|---|
| SCAN genes |

*1 row.*
<!-- /result -->

Searching by `symbol`: SQLite automatically built an index for the `UNIQUE` constraint:

```sql
EXPLAIN QUERY PLAN
SELECT * FROM genes WHERE symbol = 'TP53';
```

<!-- result -->
Output:

| detail |
|---|
| SEARCH genes USING INDEX sqlite_autoindex_genes_2 (symbol=?) |

*1 row.*
<!-- /result -->

### b. Creating an index

Suppose your pipeline often looks genes up by Entrez ID (NCBI's gene number):

```sql
EXPLAIN QUERY PLAN
SELECT symbol FROM genes WHERE entrez_id = 7157;
```

<!-- result -->
Output:

| detail |
|---|
| SCAN genes |

*1 row.*
<!-- /result -->

```sql
CREATE INDEX idx_genes_entrez ON genes(entrez_id);

EXPLAIN QUERY PLAN
SELECT symbol FROM genes WHERE entrez_id = 7157;
```

<!-- result -->
Output:

| detail |
|---|
| SEARCH genes USING INDEX idx_genes_entrez (entrez_id=?) |

*1 row.*
<!-- /result -->

`SCAN` became `SEARCH ... USING INDEX`. On 45,000 rows you won't feel it; on 50 million you will.

### c. Which columns deserve an index?

| Index it | Don't bother |
|---|---|
| Columns you filter on often (`WHERE symbol = ...`) | Tiny tables (a few hundred rows) |
| Foreign keys used in joins (`hgnc_id` in child tables) | Columns you rarely search |
| Columns you sort or group by on big tables | Columns with only a few distinct values (e.g. `origin`) used alone |

Indexes aren't free: they take disk space and slow down `INSERT`/`UPDATE` a little, because the index must be updated too.

The indexes already in this database (see `data/schema.sql`):

```sql
SELECT name AS index_name, tbl_name AS on_table
FROM sqlite_master
WHERE type = 'index' AND name LIKE 'idx_%'
ORDER BY tbl_name;
```

<!-- result -->
Output:

| index_name | on_table |
|---|---|
| idx_aliases_symbol | gene_aliases |
| idx_group_members_group | gene_group_members |
| idx_prev_symbol | gene_previous_symbols |
| idx_proteins_uniprot | gene_proteins |
| idx_genes_chromosome | genes |
| idx_genes_locus_type | genes |
| idx_genes_entrez | genes |

*7 rows.*
<!-- /result -->

### d. Queries that can't use an index

An index on `symbol` helps `symbol = 'TP53'` and `symbol LIKE 'TP5%'`-style prefix searches (when case rules allow), but not:

1. a leading wildcard: `symbol LIKE '%53'`
2. a function wrapped around the column: `lower(symbol) = 'tp53'`

```sql
EXPLAIN QUERY PLAN
SELECT * FROM genes WHERE lower(symbol) = 'tp53';
```

<!-- result -->
Output:

| detail |
|---|
| SCAN genes |

*1 row.*
<!-- /result -->

## 3. Views: saved queries

A view is a named `SELECT`. It stores no data; every time you query it, the underlying query runs. Use views to hide complicated joins and to make sure everyone in the lab uses the same definition.

```sql norun
CREATE VIEW view_name AS
SELECT ...;
```

### a. A friendly "gene summary" view

```sql
CREATE VIEW gene_summary AS
SELECT g.hgnc_id,
       g.symbol,
       g.name,
       lt.locus_group,
       g.chromosome,
       g.location,
       (SELECT GROUP_CONCAT(p.uniprot_id, ',')
          FROM gene_proteins AS p WHERE p.hgnc_id = g.hgnc_id)   AS uniprot_ids,
       (SELECT COUNT(*)
          FROM gene_aliases AS a WHERE a.hgnc_id = g.hgnc_id)     AS n_aliases,
       (SELECT COUNT(*)
          FROM clinical_variants AS v WHERE v.hgnc_id = g.hgnc_id) AS n_curated_variants
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id;
```

<!-- result -->
Output:

*Statement ran successfully (it returns no rows).*
<!-- /result -->

Now a beginner can query it like a simple table:

```sql
SELECT symbol, locus_group, location, uniprot_ids, n_aliases, n_curated_variants
FROM gene_summary
WHERE symbol IN ('CFTR', 'APOE', 'BRCA1', 'XIST');
```

<!-- result -->
Output:

| symbol | locus_group | location | uniprot_ids | n_aliases | n_curated_variants |
|---|---|---|---|---|---|
| APOE | protein-coding gene | 19q13.32 | P02649 | 0 | 2 |
| BRCA1 | protein-coding gene | 17q21.31 | P38398 | 4 | 0 |
| CFTR | protein-coding gene | 7q31.2 | P13569 | 5 | 2 |
| XIST | non-coding RNA | Xq13.2 | NULL | 4 | 0 |

*4 rows.*
<!-- /result -->

### b. A variant report view

```sql
CREATE VIEW variant_report AS
SELECT v.rsid,
       g.symbol,
       g.location,
       COALESCE(v.protein_change, '(non-coding)') AS protein_change,
       v.legacy_name,
       v.clinical_significance,
       v.condition
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id;

SELECT * FROM variant_report WHERE clinical_significance = 'drug response';
```

<!-- result -->
Output:

| rsid | symbol | location | protein_change | legacy_name | clinical_significance | condition |
|---|---|---|---|---|---|---|
| rs1799853 | CYP2C9 | 10q23.33 | p.Arg144Cys | CYP2C9*2 | drug response | Warfarin dose requirement |
| rs1057910 | CYP2C9 | 10q23.33 | p.Ile359Leu | CYP2C9*3 | drug response | Warfarin dose requirement |
| rs9923231 | VKORC1 | 16p11.2 | (non-coding) | VKORC1 -1639G>A | drug response | Warfarin dose requirement |
| rs4244285 | CYP2C19 | 10q23.33 | (non-coding) | CYP2C19*2 | drug response | Clopidogrel response |
| rs3892097 | CYP2D6 | 22q13.2 | (non-coding) | CYP2D6*4 | drug response | Codeine and tamoxifen metabolism |
| rs4149056 | SLCO1B1 | 12p12.1 | p.Val174Ala | SLCO1B1*5 | drug response | Simvastatin-induced myopathy |
| rs671 | ALDH2 | 12q24.12 | p.Glu504Lys | ALDH2*2 (E487K) | drug response | Alcohol flushing reaction |

*7 rows.*
<!-- /result -->

Views can be dropped with `DROP VIEW name;` without touching any data.

## 4. Performance habits that matter most

1. Select only the columns you need. `SELECT *` on wide tables wastes time and memory.
2. Filter early. Put conditions in `WHERE` rather than filtering in Python/R afterwards.
3. Index join and filter columns on large tables. Check with `EXPLAIN QUERY PLAN`.
4. Use `EXISTS` instead of `COUNT(*) > 0` when you only need to know whether something exists.
5. Batch writes in transactions (Lesson 13).
6. Run `ANALYZE;` occasionally on large databases so the planner has good statistics.

## 5. Exercises

1. Check whether `SELECT * FROM gene_aliases WHERE alias_symbol = 'p53'` uses an index.
2. Create a view `protein_coding_genes` with symbol, name and chromosome of protein-coding genes only. Use it to count protein-coding genes on chromosome 1.
3. Create an index on `clinical_variants(clinical_significance)` and confirm the plan uses it.

<details>
<summary>Solutions</summary>

```sql
EXPLAIN QUERY PLAN
SELECT * FROM gene_aliases WHERE alias_symbol = 'p53';
```

<!-- result -->
Output:

| detail |
|---|
| SEARCH gene_aliases USING INDEX idx_aliases_symbol (alias_symbol=?) |

*1 row.*
<!-- /result -->

```sql
CREATE VIEW protein_coding_genes AS
SELECT g.symbol, g.name, g.chromosome
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
WHERE lt.locus_group = 'protein-coding gene';

SELECT COUNT(*) AS protein_coding_on_chr1
FROM protein_coding_genes
WHERE chromosome = '1';
```

<!-- result -->
Output:

| protein_coding_on_chr1 |
|---|
| 2003 |

*1 row.*
<!-- /result -->

```sql
CREATE INDEX idx_variants_significance ON clinical_variants(clinical_significance);

EXPLAIN QUERY PLAN
SELECT rsid FROM clinical_variants WHERE clinical_significance = 'pathogenic';
```

<!-- result -->
Output:

| detail |
|---|
| SEARCH clinical_variants USING INDEX idx_variants_significance (clinical_significance=?) |

*1 row.*
<!-- /result -->

</details>

In one line: an index turns a full scan into a direct lookup, and `EXPLAIN QUERY PLAN` tells you which one you got. A view gives a long query a short name.
