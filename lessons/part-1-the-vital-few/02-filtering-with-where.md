# Lesson 02: Filtering rows with `WHERE`

> Part 1, The Vital Few · Time: 30 min · Previous: [Lesson 01](01-select-and-from.md) · Next: [Lesson 03, Sorting and limiting](03-sorting-limiting-distinct.md)

## 1. Why this matters

You rarely want all 45,632 genes. You want the genes on chromosome 17, or the pathogenic variants, or anything with "kinase" in its name. `WHERE` throws away the rows you don't need. Most of the queries I write in a normal week are just `SELECT` plus a `WHERE`.

## 2. The idea

```sql norun
SELECT columns
FROM   table
WHERE  condition;     -- keep only rows where the condition is TRUE
```

The condition is checked row by row. Rows where it is true are kept; the rest are thrown away.

## 3. Comparison operators

| Operator | Meaning | Example |
|---|---|---|
| `=` | equal | `chromosome = 'X'` |
| `<>` or `!=` | not equal | `origin <> 'somatic'` |
| `<`, `<=`, `>`, `>=` | less / greater | `date_approved >= '2020-01-01'` |
| `BETWEEN a AND b` | in a range (inclusive) | `entrez_id BETWEEN 1 AND 100` |
| `IN (...)` | matches any value in a list | `symbol IN ('TP53', 'BRCA1')` |
| `LIKE` | text pattern | `name LIKE '%kinase%'` |
| `IS NULL` / `IS NOT NULL` | missing / present value | `chromosome IS NULL` |

Text values go in single quotes (`'BRCA1'`). Numbers do not.

## 4. Worked examples

### a. Exact match

Look up one gene by its symbol, the most common query in bioinformatics.

```sql
SELECT hgnc_id, symbol, name, location
FROM genes
WHERE symbol = 'TP53';
```

<!-- result -->
Output:

| hgnc_id | symbol | name | location |
|---|---|---|---|
| HGNC:11998 | TP53 | tumor protein p53 | 17p13.1 |

*1 row.*
<!-- /result -->

### b. Combine conditions with `AND` / `OR`

Pathogenic germline variants (inherited, not acquired in a tumour):

```sql
SELECT rsid, legacy_name, condition
FROM clinical_variants
WHERE clinical_significance = 'pathogenic'
  AND origin = 'germline';
```

<!-- result -->
Output:

| rsid | legacy_name | condition |
|---|---|---|
| rs334 | HbS (E6V) | Sickle cell disease |
| rs113993960 | F508del | Cystic fibrosis |
| rs75527207 | G551D | Cystic fibrosis |
| rs1800562 | C282Y | Hereditary hemochromatosis |
| rs5030858 | R408W | Phenylketonuria |
| rs76763715 | N370S | Gaucher disease |

*6 rows.*
<!-- /result -->

`AND` needs both conditions to be true; `OR` needs at least one.

> Watch out: `AND` is evaluated before `OR`. When you mix them, use brackets so the database does what you mean.

```sql
SELECT rsid, legacy_name, clinical_significance
FROM clinical_variants
WHERE (clinical_significance = 'risk factor' OR clinical_significance = 'trait')
  AND consequence = 'missense_variant';
```

<!-- result -->
Output:

| rsid | legacy_name | clinical_significance |
|---|---|---|
| rs6025 | Factor V Leiden (R506Q) | risk factor |
| rs429358 | APOE e4 (C112R) | risk factor |
| rs7412 | APOE e2 (R158C) | risk factor |
| rs2231142 | Q141K | risk factor |
| rs1801133 | C677T | risk factor |

*5 rows.*
<!-- /result -->

### c. `IN` for a gene list

Biologists constantly ask "what about *these* genes?". `IN` is the tidy way to write many `OR`s.

```sql
SELECT symbol, name, location
FROM genes
WHERE symbol IN ('BRCA1', 'BRCA2', 'PALB2', 'ATM', 'CHEK2');
```

<!-- result -->
Output:

| symbol | name | location |
|---|---|---|
| ATM | ATM serine/threonine kinase | 11q22.3 |
| BRCA1 | BRCA1 DNA repair associated | 17q21.31 |
| BRCA2 | BRCA2 DNA repair associated | 13q13.1 |
| CHEK2 | checkpoint kinase 2 | 22q12.1 |
| PALB2 | partner and localizer of BRCA2 | 16p12.2 |

*5 rows.*
<!-- /result -->

### d. `LIKE` for patterns

`%` matches any run of characters (including none). `_` matches exactly one character. In SQLite, `LIKE` ignores upper/lower case for English letters.

All the HOX genes of cluster A (`HOXA1`, `HOXA2`, ...):

```sql
SELECT symbol, name, location
FROM genes
WHERE symbol LIKE 'HOXA%';
```

<!-- result -->
Output:

| symbol | name | location |
|---|---|---|
| HOXA-AS2 | HOXA cluster antisense RNA 2 | 7p15.2 |
| HOXA-AS3 | HOXA cluster antisense RNA 3 | 7p15.2 |
| HOXA1 | homeobox A1 | 7p15.2 |
| HOXA2 | homeobox A2 | 7p15.2 |
| HOXA3 | homeobox A3 | 7p15.2 |
| HOXA4 | homeobox A4 | 7p15.2 |
| HOXA5 | homeobox A5 | 7p15.2 |
| HOXA6 | homeobox A6 | 7p15.2 |
| HOXA7 | homeobox A7 | 7p15.2 |
| HOXA9 | homeobox A9 | 7p15.2 |

*17 rows; first 10 shown.*
<!-- /result -->

Genes whose name mentions insulin anywhere:

```sql
SELECT symbol, name
FROM genes
WHERE name LIKE '%insulin%';
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| IDE | insulin degrading enzyme |
| IGF1 | insulin like growth factor 1 |
| IGF1R | insulin like growth factor 1 receptor |
| IGF2 | insulin like growth factor 2 |
| IGF2BP1 | insulin like growth factor 2 mRNA binding protein 1 |
| IGF2BP2 | insulin like growth factor 2 mRNA binding protein 2 |
| IGF2BP3 | insulin like growth factor 2 mRNA binding protein 3 |
| IGF2R | insulin like growth factor 2 receptor |
| IGFALS | insulin like growth factor binding protein acid labile subunit |
| IGFBP1 | insulin like growth factor binding protein 1 |

*30 rows; first 10 shown.*
<!-- /result -->

### e. Ranges with `BETWEEN` and dates

Dates are stored as text in ISO format (`YYYY-MM-DD`), which sorts correctly, so ordinary comparisons work. Genes approved in the first week of 2024:

```sql
SELECT symbol, name, date_approved
FROM genes
WHERE date_approved BETWEEN '2024-01-01' AND '2024-01-07';
```

<!-- result -->
Output:

*(no rows)*
<!-- /result -->

### f. `NULL`, the missing value

`NULL` means "unknown / not recorded". It is not zero and not an empty string, and it never equals anything, not even another `NULL`. That is why you must test it with `IS NULL`, never `= NULL`.

Genes that are not placed on any chromosome:

```sql
SELECT symbol, name, location
FROM genes
WHERE chromosome IS NULL;
```

<!-- result -->
Output:

| symbol | name | location |
|---|---|---|
| G6PR | glucose-6-phosphatase regulator | reserved |
| GPR36 | G protein-coupled receptor 36 | reserved |
| GSE1-AS1 | GSE1 antisense RNA 1 | NULL |
| GZMH-AS1 | GZMH and GMZB antisense RNA 1 | NULL |
| IGKV1OR-4 | immunoglobulin kappa variable 1/OR-4 (pseudogene) | reserved |
| LGTN | ligatin | reserved |
| LINC03134 | long independently transcribed non-coding RNA 3134 | NULL |
| LMOD1-AS1 | LMOD2 antisense RNA 1 | NULL |
| ANKRD20A14P | ankyrin repeat domain 20 family member A14, pseudogene | unplaced |
| ASNSP5 | ASNS pseudogene 5 | unplaced |

*36 rows; first 10 shown.*
<!-- /result -->

Proof that `= NULL` silently returns nothing:

```sql
SELECT COUNT(*) AS rows_found
FROM genes
WHERE chromosome = NULL;
```

<!-- result -->
Output:

| rows_found |
|---|
| 0 |

*1 row.*
<!-- /result -->

### g. `NOT`

`NOT` flips a condition: `NOT IN`, `NOT LIKE`, `IS NOT NULL`. Protein-coding genes on chromosome 21 whose symbols don't start with "KRTAP" (keratin-associated proteins, a big family that clutters the list):

```sql
SELECT g.symbol, g.name
FROM genes AS g
WHERE g.chromosome = '21'
  AND g.locus_type_id = 1          -- 1 = 'gene with protein product'
  AND g.symbol NOT LIKE 'KRTAP%'
LIMIT 10;
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| ABCG1 | ATP binding cassette subfamily G member 1 |
| ADAMTS1 | ADAM metallopeptidase with thrombospondin type 1 motif 1 |
| ADAMTS5 | ADAM metallopeptidase with thrombospondin type 1 motif 5 |
| ADARB1 | adenosine deaminase RNA specific B1 |
| AGPAT3 | 1-acylglycerol-3-phosphate O-acyltransferase 3 |
| AIRE | autoimmune regulator |
| ERG | ETS transcription factor ERG |
| ETS2 | ETS proto-oncogene 2, transcription factor |
| EVA1C | eva-1 homolog C |
| FAM3B | FAM3 metabolism regulating signaling molecule B |

*10 rows.*
<!-- /result -->

(Hard-coding `locus_type_id = 1` is a shortcut. In Lesson 05 you will join to `locus_types` and filter on the readable name instead.)

## 5. Common mistakes

| Mistake | Fix |
|---|---|
| `WHERE symbol = "TP53"` | Use single quotes for text. Double quotes mean a *column name* in standard SQL. |
| `WHERE chromosome = 17` | `chromosome` is text (because of `X`, `Y`, `MT`). Write `'17'`. |
| `WHERE chromosome = NULL` | Use `IS NULL`. |
| `WHERE a = 1 OR b = 2 AND c = 3` | Add brackets: `(a = 1 OR b = 2) AND c = 3` |
| `WHERE symbol LIKE 'HOXA'` | Without `%`, `LIKE` behaves like `=`. Use `'HOXA%'`. |

## 6. Exercises

1. Find all genes on the mitochondrial chromosome (`'MT'`). Show symbol and name.
2. Find the clinical variants that change drug response.
3. Find genes whose symbol starts with `CYP2` (the cytochrome P450 family 2 drug-metabolising enzymes).
4. Find genes that do not have an Ensembl ID. How many are there? *(Use `COUNT(*)`, as in Example 6.)*

<details>
<summary>Solutions</summary>

```sql
SELECT symbol, name
FROM genes
WHERE chromosome = 'MT';
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| MT-7SDNA | mitochondrially encoded 7S DNA |
| MT-ATP6 | mitochondrially encoded ATP synthase membrane subunit 6 |
| MT-ATP8 | mitochondrially encoded ATP synthase membrane subunit 8 |
| MT-ATT | mitochondrially encoded membrane attachment site |
| MT-CO1 | mitochondrially encoded cytochrome c oxidase I |
| MT-CO2 | mitochondrially encoded cytochrome c oxidase II |
| MT-CO3 | mitochondrially encoded cytochrome c oxidase III |
| MT-CSB1 | mitochondrially encoded conserved sequence block I |
| MT-CSB2 | mitochondrially encoded conserved sequence block II |
| MT-CSB3 | mitochondrially encoded conserved sequence block III |

*56 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT rsid, legacy_name, condition
FROM clinical_variants
WHERE clinical_significance = 'drug response';
```

<!-- result -->
Output:

| rsid | legacy_name | condition |
|---|---|---|
| rs1799853 | CYP2C9*2 | Warfarin dose requirement |
| rs1057910 | CYP2C9*3 | Warfarin dose requirement |
| rs9923231 | VKORC1 -1639G>A | Warfarin dose requirement |
| rs4244285 | CYP2C19*2 | Clopidogrel response |
| rs3892097 | CYP2D6*4 | Codeine and tamoxifen metabolism |
| rs4149056 | SLCO1B1*5 | Simvastatin-induced myopathy |
| rs671 | ALDH2*2 (E487K) | Alcohol flushing reaction |

*7 rows.*
<!-- /result -->

```sql
SELECT symbol, name
FROM genes
WHERE symbol LIKE 'CYP2%';
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| CYP2A6 | cytochrome P450 family 2 subfamily A member 6 |
| CYP2A7 | cytochrome P450 family 2 subfamily A member 7 |
| CYP2A7P1 | cytochrome P450 family 2 subfamily A member 7 pseudogene 1 |
| CYP2A7P2 | cytochrome P450 family 2 subfamily A member 7 pseudogene 2 |
| CYP2A13 | cytochrome P450 family 2 subfamily A member 13 |
| CYP2AB1P | cytochrome P450 family 2 subfamily AB member 1, pseudogene |
| CYP2AC1P | cytochrome P450 family 2 subfamily AC member 1, pseudogene |
| CYP2B6 | cytochrome P450 family 2 subfamily B member 6 |
| CYP2B7P | cytochrome P450 family 2 subfamily B member 7, pseudogene |
| CYP2C8 | cytochrome P450 family 2 subfamily C member 8 |

*49 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT COUNT(*) AS genes_without_ensembl
FROM genes
WHERE ensembl_gene_id IS NULL;
```

<!-- result -->
Output:

| genes_without_ensembl |
|---|
| 2659 |

*1 row.*
<!-- /result -->

</details>

In one line: `WHERE` keeps rows where the condition is true. With `=`, `IN`, `LIKE`, `AND`/`OR` and `IS NULL` you can answer most "find me the..." questions.
