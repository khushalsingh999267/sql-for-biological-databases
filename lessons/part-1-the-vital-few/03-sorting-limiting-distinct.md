# Lesson 03: Sorting, limiting and removing duplicates

> Part 1, The Vital Few · Time: 20 min · Previous: [Lesson 02](02-filtering-with-where.md) · Next: [Lesson 04, Aggregation](04-aggregation-group-by.md)

## 1. Why this matters

"Show me the 10 newest genes." "Which consequence types are in this table?" Questions like these need the rows sorted, cut down, or de-duplicated before they make sense to a reader.

## 2. The idea

```sql norun
SELECT DISTINCT columns        -- DISTINCT: drop duplicate rows (optional)
FROM   table
WHERE  condition
ORDER BY column [ASC | DESC]   -- ASC = smallest first (default), DESC = largest first
LIMIT  n                       -- keep only the first n rows
OFFSET m;                      -- ...after skipping m rows (optional)
```

> Important: a table has no guaranteed order. If the order of rows matters, you must say `ORDER BY`. Without it, today's output might differ tomorrow.

## 3. Worked examples

### a. `ORDER BY`

The most recently approved gene symbols:

```sql
SELECT symbol, name, date_approved
FROM genes
ORDER BY date_approved DESC
LIMIT 10;
```

<!-- result -->
Output:

| symbol | name | date_approved |
|---|---|---|
| MATCAP2-AS1 | MATCAP2 antisense RNA 1 | 2026-12-04 |
| PDE1C-AS2 | PDE1C antisense RNA 2 | 2026-12-04 |
| BBS9-AS1 | BBS9 antisense RNA 1 | 2026-12-04 |
| BBS9-AS2 | BBS9 antisense RNA 2 | 2026-12-04 |
| RALA-AS1 | RALA antisense RNA 1 | 2026-12-04 |
| RALA-DT | RALA divergent transcript | 2026-12-04 |
| RP9-AS1 | RP9 antisense RNA 1 | 2026-12-04 |
| STARD3NL-AS1 | STARD3NL antisense RNA 1 | 2026-12-04 |
| TBX20-AS1 | TBX20 antisense RNA 1 | 2026-12-04 |
| EEPD1-AS1 | EEPD1 antisense RNA 1 | 2026-12-04 |

*10 rows.*
<!-- /result -->

### b. Sort by several columns

Sort by the first column; rows that tie are then sorted by the second, and so on.

```sql
SELECT clinical_significance, rsid, legacy_name
FROM clinical_variants
ORDER BY clinical_significance, rsid;
```

<!-- result -->
Output:

| clinical_significance | rsid | legacy_name |
|---|---|---|
| drug response | rs1057910 | CYP2C9*3 |
| drug response | rs1799853 | CYP2C9*2 |
| drug response | rs3892097 | CYP2D6*4 |
| drug response | rs4149056 | SLCO1B1*5 |
| drug response | rs4244285 | CYP2C19*2 |
| drug response | rs671 | ALDH2*2 (E487K) |
| drug response | rs9923231 | VKORC1 -1639G>A |
| pathogenic | rs113488022 | V600E |
| pathogenic | rs113993960 | F508del |
| pathogenic | rs121913529 | G12D |

*23 rows; first 10 shown.*
<!-- /result -->

### c. The chromosome-sorting trap

`chromosome` is stored as text, and text sorts character by character: `'10'` comes before `'2'` because `'1'` < `'2'`.

```sql
SELECT chromosome
FROM chromosomes
ORDER BY chromosome
LIMIT 6;
```

<!-- result -->
Output:

| chromosome |
|---|
| 1 |
| 10 |
| 11 |
| 12 |
| 13 |
| 14 |

*6 rows.*
<!-- /result -->

That is why the `chromosomes` table has a `sort_order` column. Sort by it instead:

```sql
SELECT chromosome, chromosome_type
FROM chromosomes
ORDER BY sort_order
LIMIT 6;
```

<!-- result -->
Output:

| chromosome | chromosome_type |
|---|---|
| 1 | autosome |
| 2 | autosome |
| 3 | autosome |
| 4 | autosome |
| 5 | autosome |
| 6 | autosome |

*6 rows.*
<!-- /result -->

This "text that looks like numbers" problem shows up everywhere in biology (chromosomes, plate wells `A10` vs `A2`, sample IDs). Lookup tables with an explicit sort order are the clean fix. `CAST(chromosome AS INTEGER)` is a quick fix but turns `X`, `Y` and `MT` into 0.

### d. `LIMIT` and `OFFSET` for paging

Rows 11 to 15 of the alphabetical gene list (skip 10, take 5), the way a web page shows "page 3":

```sql
SELECT symbol
FROM genes
ORDER BY symbol
LIMIT 5 OFFSET 10;
```

<!-- result -->
Output:

| symbol |
|---|
| A4GNT |
| AAAS |
| AACS |
| AACSP1 |
| AADAC |

*5 rows.*
<!-- /result -->

### e. `DISTINCT`

Which different consequence types appear in our variants table?

```sql
SELECT DISTINCT consequence
FROM clinical_variants
ORDER BY consequence;
```

<!-- result -->
Output:

| consequence |
|---|
| inframe_deletion |
| intron_variant |
| missense_variant |
| splice_variant |
| stop_gained |
| upstream_gene_variant |

*6 rows.*
<!-- /result -->

`DISTINCT` applies to the whole row, not to one column. With two columns you get each distinct *combination*:

```sql
SELECT DISTINCT clinical_significance, origin
FROM clinical_variants
ORDER BY clinical_significance;
```

<!-- result -->
Output:

| clinical_significance | origin |
|---|---|
| drug response | germline |
| pathogenic | germline |
| pathogenic | somatic |
| risk factor | germline |
| trait | germline |

*5 rows.*
<!-- /result -->

### f. Where do `NULL`s go?

In SQLite, `NULL` sorts first in ascending order. Genes with no approval date jump to the top:

```sql
SELECT symbol, date_approved
FROM genes
ORDER BY date_approved
LIMIT 3;
```

<!-- result -->
Output:

| symbol | date_approved |
|---|---|
| ABCB4P1 | NULL |
| ACSBG3P | NULL |
| ADISSPP1 | NULL |

*3 rows.*
<!-- /result -->

Push them to the end with `NULLS LAST` (SQLite 3.30+, PostgreSQL), or simply filter them out:

```sql
SELECT symbol, date_approved
FROM genes
WHERE date_approved IS NOT NULL
ORDER BY date_approved
LIMIT 5;
```

<!-- result -->
Output:

| symbol | date_approved |
|---|---|
| A2M | 1986-01-01 |
| ABCB1 | 1986-01-01 |
| ABCD1 | 1986-01-01 |
| ABL1 | 1986-01-01 |
| ABL2 | 1986-01-01 |

*5 rows.*
<!-- /result -->

These are some of the oldest approved human gene symbols.

## 4. Common mistakes

| Mistake | Fix |
|---|---|
| Using `LIMIT 10` to get "the top 10" without `ORDER BY` | You get 10 *arbitrary* rows. Always pair `LIMIT` with `ORDER BY`. |
| Sorting chromosomes as text | Use a sort key (`sort_order`). |
| `SELECT DISTINCT symbol, name` to de-duplicate symbols | `DISTINCT` works on the whole row. |
| `ORDER BY` placed before `WHERE` | Clause order is fixed: `SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY, LIMIT`. |

## 5. Exercises

1. List the 5 genes with the longest names (hint: `ORDER BY length(name) DESC`).
2. List the distinct conditions in `clinical_variants`, alphabetically.
3. List all sex chromosomes and the mitochondrial chromosome, in natural order.

<details>
<summary>Solutions</summary>

```sql
SELECT symbol, name, length(name) AS name_length
FROM genes
ORDER BY name_length DESC
LIMIT 5;
```

<!-- result -->
Output:

| symbol | name | name_length |
|---|---|---|
| GART | phosphoribosylglycinamide formyltransferase, phosphoribosylglycinamide synthetase, phosphoribosylaminoimidazole synthetase | 122 |
| MTHFD2P1 | methylenetetrahydrofolate dehydrogenase (NADP+ dependent) 2, methenyltetrahydrofolate cyclohydrolase pseudogene 1 | 113 |
| MTHFD2P2 | methylenetetrahydrofolate dehydrogenase (NADP+ dependent) 2, methenyltetrahydrofolate cyclohydrolase pseudogene 2 | 113 |
| MTHFD2P3 | methylenetetrahydrofolate dehydrogenase (NADP+ dependent) 2, methenyltetrahydrofolate cyclohydrolase pseudogene 3 | 113 |
| MTHFD2P4 | methylenetetrahydrofolate dehydrogenase (NADP+ dependent) 2, methenyltetrahydrofolate cyclohydrolase pseudogene 4 | 113 |

*5 rows.*
<!-- /result -->

```sql
SELECT DISTINCT condition
FROM clinical_variants
ORDER BY condition;
```

<!-- result -->
Output:

| condition |
|---|
| Alcohol flushing reaction |
| Alzheimer disease |
| Blue/brown eye colour |
| Clopidogrel response |
| Codeine and tamoxifen metabolism |
| Cystic fibrosis |
| Gaucher disease |
| Gout and high serum urate |
| Hereditary hemochromatosis |
| Hyperlipoproteinemia type III |

*20 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT chromosome, chromosome_type
FROM chromosomes
WHERE chromosome_type IN ('sex', 'mitochondrial')
ORDER BY sort_order;
```

<!-- result -->
Output:

| chromosome | chromosome_type |
|---|---|
| X | sex |
| Y | sex |
| MT | mitochondrial |

*3 rows.*
<!-- /result -->

</details>

In one line: `ORDER BY` with `LIMIT` gives you a top N, and `DISTINCT` lists the different values. If you didn't write `ORDER BY`, don't trust the order.
