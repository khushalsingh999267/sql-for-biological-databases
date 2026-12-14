# Lesson 01: `SELECT` and `FROM`, reading a table

> Part 1, The Vital Few · Time: 20 min · Previous: [The database](../../docs/02-the-database.md) · Next: [Lesson 02, Filtering with `WHERE`](02-filtering-with-where.md)

## 1. Why this matters

Every query you write starts with `SELECT`. When I open a database I haven't seen before, whether it's Ensembl, ClinVar or a lab LIMS, the first thing I do is look at a few rows. `SELECT ... FROM ...` is how you do that.

## 2. The idea

A table is a grid. Rows are things (here, one row = one human gene); columns are facts about each thing (symbol, name, chromosome ...).

```sql norun
SELECT column1, column2     -- which columns you want to see
FROM   table_name;          -- which table they live in
```

1. `SELECT` picks columns.
2. `FROM` names the table.
3. The semicolon `;` ends the statement.
4. SQL keywords are not case-sensitive (`select` works too) but writing them in CAPITALS makes queries easier to read.

## 3. Worked examples

### a. Peek at a few genes

`LIMIT` stops after a number of rows. Always use it when exploring a table with 45,000 rows; you will meet it properly in Lesson 03.

```sql
SELECT symbol, name, location
FROM genes
LIMIT 5;
```

<!-- result -->
Output:

| symbol | name | location |
|---|---|---|
| A1BG | alpha-1-B glycoprotein | 19q13.43 |
| A1BG-AS1 | A1BG antisense RNA 1 | 19q13.43 |
| A1CF | APOBEC1 complementation factor | 10q11.23 |
| A2M | alpha-2-macroglobulin | 12p13.31 |
| A2M-AS1 | A2M antisense RNA 1 | 12p13.31 |

*5 rows.*
<!-- /result -->

Read it out loud: *"Select the symbol, name and location from the genes table, and stop after 5 rows."*

### b. Every column with `*`

`*` means "all columns". Great for exploring, bad for real work (you pull data you don't need, and your query breaks silently if columns change).

```sql
SELECT *
FROM clinical_variants
LIMIT 3;
```

<!-- result -->
Output:

| variant_id | rsid | hgnc_id | protein_change | legacy_name | consequence | clinical_significance | condition | origin |
|---|---|---|---|---|---|---|---|---|
| 1 | rs334 | HGNC:4827 | p.Glu7Val | HbS (E6V) | missense_variant | pathogenic | Sickle cell disease | germline |
| 2 | rs113993960 | HGNC:1884 | p.Phe508del | F508del | inframe_deletion | pathogenic | Cystic fibrosis | germline |
| 3 | rs75527207 | HGNC:1884 | p.Gly551Asp | G551D | missense_variant | pathogenic | Cystic fibrosis | germline |

*3 rows.*
<!-- /result -->

### c. Rename columns with `AS`

An alias gives a column a friendlier name in the output. It does not change the table.

```sql
SELECT rsid            AS variant,
       legacy_name     AS known_as,
       condition       AS disease
FROM clinical_variants
LIMIT 4;
```

<!-- result -->
Output:

| variant | known_as | disease |
|---|---|---|
| rs334 | HbS (E6V) | Sickle cell disease |
| rs113993960 | F508del | Cystic fibrosis |
| rs75527207 | G551D | Cystic fibrosis |
| rs1800562 | C282Y | Hereditary hemochromatosis |

*4 rows.*
<!-- /result -->

### d. Calculated columns

`SELECT` can compute new values. `||` glues text together and `length()` counts characters.

```sql
SELECT symbol,
       symbol || ' (' || location || ')' AS label,
       length(name)                       AS name_length
FROM genes
LIMIT 5;
```

<!-- result -->
Output:

| symbol | label | name_length |
|---|---|---|
| A1BG | A1BG (19q13.43) | 22 |
| A1BG-AS1 | A1BG-AS1 (19q13.43) | 20 |
| A1CF | A1CF (10q11.23) | 30 |
| A2M | A2M (12p13.31) | 21 |
| A2M-AS1 | A2M-AS1 (12p13.31) | 19 |

*5 rows.*
<!-- /result -->

### e. Asking the database about itself

Every SQLite file has a hidden table called `sqlite_master` that lists its tables. This is how you explore a database nobody has documented for you.

```sql
SELECT name
FROM sqlite_master
WHERE type = 'table'
ORDER BY name;
```

<!-- result -->
Output:

| name |
|---|
| chromosomes |
| clinical_variants |
| db_info |
| gene_aliases |
| gene_enzymes |
| gene_group_members |
| gene_groups |
| gene_previous_symbols |
| gene_proteins |
| genes |

*11 rows; first 10 shown.*
<!-- /result -->

(In the `sqlite3` command-line tool you can also type `.tables` and `.schema genes`.)

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `SELECT symbol name FROM genes` (missing comma) | SQLite treats `name` as an alias, so you get one column called `name` that holds symbols | Put a comma between columns |
| `SELECT * FROM genes` with no `LIMIT` | 45,632 rows flood your screen | Add `LIMIT 10` while exploring |
| `SELECT Symbol FROM Genes` | Works in SQLite (names are case-insensitive) but not everywhere | Match the exact names in the schema |

## 5. Exercises

1. Show the `hgnc_id`, `symbol` and `ensembl_gene_id` of the first 5 genes.
2. Show every column of the `chromosomes` table.
3. For the first 5 clinical variants, show the rsid and a column called `description` that reads like `HBB p.Glu7Val`. *(Hint: the table has `hgnc_id`, not the symbol. For now, combine `rsid` and `protein_change` instead; joining to get the symbol comes in Lesson 05.)*

<details>
<summary>Solutions</summary>

```sql
SELECT hgnc_id, symbol, ensembl_gene_id
FROM genes
LIMIT 5;
```

<!-- result -->
Output:

| hgnc_id | symbol | ensembl_gene_id |
|---|---|---|
| HGNC:5 | A1BG | ENSG00000121410 |
| HGNC:37133 | A1BG-AS1 | ENSG00000268895 |
| HGNC:24086 | A1CF | ENSG00000148584 |
| HGNC:7 | A2M | ENSG00000175899 |
| HGNC:27057 | A2M-AS1 | ENSG00000245105 |

*5 rows.*
<!-- /result -->

```sql
SELECT * FROM chromosomes;
```

<!-- result -->
Output:

| chromosome | sort_order | chromosome_type |
|---|---|---|
| 1 | 1 | autosome |
| 2 | 2 | autosome |
| 3 | 3 | autosome |
| 4 | 4 | autosome |
| 5 | 5 | autosome |
| 6 | 6 | autosome |
| 7 | 7 | autosome |
| 8 | 8 | autosome |
| 9 | 9 | autosome |
| 10 | 10 | autosome |

*25 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT rsid, rsid || ' ' || protein_change AS description
FROM clinical_variants
LIMIT 5;
```

<!-- result -->
Output:

| rsid | description |
|---|---|
| rs334 | rs334 p.Glu7Val |
| rs113993960 | rs113993960 p.Phe508del |
| rs75527207 | rs75527207 p.Gly551Asp |
| rs1800562 | rs1800562 p.Cys282Tyr |
| rs5030858 | rs5030858 p.Arg408Trp |

*5 rows.*
<!-- /result -->

</details>

In one line: `SELECT` picks the columns and `FROM` picks the table. The rest of the course adds to these two words.
