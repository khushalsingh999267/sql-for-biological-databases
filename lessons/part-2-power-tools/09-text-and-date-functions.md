# Lesson 09: Text and date functions, parsing biological identifiers

> Part 2, Power Tools · Time: 30 min · Previous: [Lesson 08](08-subqueries-and-ctes.md) · Next: [Lesson 10, Window functions](10-window-functions.md)

## 1. Why this matters

Biology is full of identifiers that pack several facts into one string:

| Identifier | Packed information |
|---|---|
| `17q21.31` | chromosome 17, long arm (q), region 2, band 1, sub-band 31 |
| `p.Glu7Val` | protein change: glutamate at position 7 becomes valine |
| `2.7.11.1` | EC enzyme class 2 (transferase) › 7 (phosphorus groups) › 11 › 1 |
| `ENSG00000012048` | Ensembl, Gene, then a number |
| `NM_007294` | RefSeq, curated mRNA |

String functions let you pull these apart inside the database. No copying into Excel and splitting columns by hand.

## 2. The core text functions (SQLite)

| Function | Does | Example → result |
|---|---|---|
| `length(s)` | number of characters | `length('BRCA1')` → 5 |
| `upper(s)`, `lower(s)` | change case | `lower('TP53')` → `tp53` |
| `substr(s, start, n)` | piece of text (1-based) | `substr('ENSG00000012048', 1, 4)` → `ENSG` |
| `instr(s, find)` | position of `find`, 0 if absent | `instr('17q21.31', 'q')` → 3 |
| `replace(s, a, b)` | swap all `a` for `b` | `replace('HGNC:1100', 'HGNC:', '')` → `1100` |
| `trim(s)` | strip spaces at both ends | `trim('  TP53 ')` → `TP53` |
| `a \|\| b` | concatenate | `'chr' \|\| '17'` → `chr17` |
| `printf(fmt, ...)` | formatted text | `printf('%05d', 42)` → `00042` |
| `CAST(x AS INTEGER)` | convert type | `CAST('1100' AS INTEGER)` → 1100 |

Try them all at once (a `SELECT` without `FROM` just evaluates expressions):

```sql
SELECT length('BRCA1')                     AS len,
       lower('TP53')                       AS lowered,
       substr('ENSG00000012048', 1, 4)     AS prefix,
       instr('17q21.31', 'q')              AS q_position,
       replace('HGNC:1100', 'HGNC:', '')   AS numeric_part,
       'chr' || '17'                       AS ucsc_style,
       printf('%05d', 42)                  AS padded;
```

<!-- result -->
Output:

| len | lowered | prefix | q_position | numeric_part | ucsc_style | padded |
|---|---|---|---|---|---|---|
| 5 | tp53 | ENSG | 3 | 1100 | chr17 | 00042 |

*1 row.*
<!-- /result -->

## 3. Worked examples

### a. Split a cytogenetic band

Combine `instr` and `substr` to cut `17q21.31` into chromosome, arm and band:

```sql
SELECT symbol,
       location,
       chromosome,
       CASE WHEN instr(location, 'p') > 0 THEN 'p' ELSE 'q' END AS arm,
       substr(location,
              CASE WHEN instr(location, 'p') > 0 THEN instr(location, 'p')
                   ELSE instr(location, 'q') END + 1)            AS band
FROM genes
WHERE symbol IN ('BRCA1', 'BRCA2', 'TP53', 'HBB', 'DMD', 'SRY');
```

<!-- result -->
Output:

| symbol | location | chromosome | arm | band |
|---|---|---|---|---|
| BRCA1 | 17q21.31 | 17 | q | 21.31 |
| BRCA2 | 13q13.1 | 13 | q | 13.1 |
| DMD | Xp21.2-p21.1 | X | p | 21.2-p21.1 |
| HBB | 11p15.4 | 11 | p | 15.4 |
| SRY | Yp11.2 | Y | p | 11.2 |
| TP53 | 17p13.1 | 17 | p | 13.1 |

*6 rows.*
<!-- /result -->

Now you can count genes per chromosome arm:

```sql
SELECT g.chromosome,
       SUM(CASE WHEN instr(g.location, 'p') > 0 THEN 1 ELSE 0 END) AS p_arm,
       SUM(CASE WHEN instr(g.location, 'q') > 0 THEN 1 ELSE 0 END) AS q_arm
FROM genes AS g
JOIN chromosomes AS c ON g.chromosome = c.chromosome
WHERE c.chromosome_type <> 'mitochondrial'
GROUP BY g.chromosome
ORDER BY c.sort_order
LIMIT 6;
```

<!-- result -->
Output:

| chromosome | p_arm | q_arm |
|---|---|---|
| 1 | 2186 | 2104 |
| 2 | 1181 | 1882 |
| 3 | 1136 | 1444 |
| 4 | 581 | 1438 |
| 5 | 481 | 1778 |
| 6 | 1534 | 1181 |

*6 rows.*
<!-- /result -->

### b. Unpack an HGVS protein change

`p.Glu7Val` = `p.` + 3-letter reference amino acid + position + 3-letter new amino acid. For simple substitutions:

```sql
SELECT rsid,
       protein_change,
       substr(protein_change, 3, 3)                                   AS ref_aa,
       CAST(substr(protein_change, 6) AS INTEGER)                     AS position,
       substr(protein_change, length(protein_change) - 2)             AS alt_aa
FROM clinical_variants
WHERE consequence = 'missense_variant'
ORDER BY position
LIMIT 8;
```

<!-- result -->
Output:

| rsid | protein_change | ref_aa | position | alt_aa |
|---|---|---|---|---|
| rs334 | p.Glu7Val | Glu | 7 | Val |
| rs121913529 | p.Gly12Asp | Gly | 12 | Asp |
| rs429358 | p.Cys130Arg | Cys | 130 | Arg |
| rs2231142 | p.Gln141Lys | Gln | 141 | Lys |
| rs1799853 | p.Arg144Cys | Arg | 144 | Cys |
| rs4149056 | p.Val174Ala | Val | 174 | Ala |
| rs7412 | p.Arg176Cys | Arg | 176 | Cys |
| rs1801133 | p.Ala222Val | Ala | 222 | Val |

*8 rows.*
<!-- /result -->

`CAST(substr('p.Glu7Val', 6) AS INTEGER)` works because SQLite reads the leading digits `7` and stops at `Val`.

### c. Group EC numbers by top-level class

```sql
SELECT substr(ec_number, 1, instr(ec_number, '.') - 1) AS ec_class,
       CASE substr(ec_number, 1, instr(ec_number, '.') - 1)
           WHEN '1' THEN 'Oxidoreductases'
           WHEN '2' THEN 'Transferases'
           WHEN '3' THEN 'Hydrolases'
           WHEN '4' THEN 'Lyases'
           WHEN '5' THEN 'Isomerases'
           WHEN '6' THEN 'Ligases'
           WHEN '7' THEN 'Translocases'
       END AS class_name,
       COUNT(DISTINCT hgnc_id) AS n_genes
FROM gene_enzymes
GROUP BY ec_class
ORDER BY ec_class;
```

<!-- result -->
Output:

| ec_class | class_name | n_genes |
|---|---|---|
| 1 | Oxidoreductases | 415 |
| 2 | Transferases | 804 |
| 3 | Hydrolases | 614 |
| 4 | Lyases | 117 |
| 5 | Isomerases | 67 |
| 6 | Ligases | 97 |
| 7 | Translocases | 69 |

*7 rows.*
<!-- /result -->

### d. Build links and IDs for other tools

Generate ready-to-click URLs and a UCSC-style chromosome name:

```sql
SELECT symbol,
       'chr' || chromosome                                            AS ucsc_chrom,
       'https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/' || hgnc_id AS hgnc_url,
       'https://www.ensembl.org/id/' || ensembl_gene_id               AS ensembl_url
FROM genes
WHERE symbol IN ('CFTR', 'HBB');
```

<!-- result -->
Output:

| symbol | ucsc_chrom | hgnc_url | ensembl_url |
|---|---|---|---|
| CFTR | chr7 | https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/HGNC:1884 | https://www.ensembl.org/id/ENSG00000001626 |
| HBB | chr11 | https://www.genenames.org/data/gene-symbol-report/#!/hgnc_id/HGNC:4827 | https://www.ensembl.org/id/ENSG00000244734 |

*2 rows.*
<!-- /result -->

### e. `LIKE` vs `GLOB` (case sensitivity)

`LIKE` ignores case in SQLite; `GLOB` is case-sensitive and uses `*` and `?` like a Unix shell. Mouse-style symbols (`Trp53`) vs human (`TP53`) is a real-world case where this matters.

```sql
SELECT
    (SELECT COUNT(*) FROM genes WHERE symbol LIKE 'tp53%') AS like_matches,
    (SELECT COUNT(*) FROM genes WHERE symbol GLOB 'tp53*') AS glob_lowercase,
    (SELECT COUNT(*) FROM genes WHERE symbol GLOB 'TP53*') AS glob_uppercase;
```

<!-- result -->
Output:

| like_matches | glob_lowercase | glob_uppercase |
|---|---|---|
| 23 | 0 | 23 |

*1 row.*
<!-- /result -->

`GLOB` also supports character classes like `[0-9]`. Symbols that contain *a digit, then a capital P, then a digit* (the HGNC pattern for numbered pseudogenes, such as `RPL21P28`):

```sql
SELECT COUNT(*) AS pseudogene_style_symbols
FROM genes
WHERE symbol GLOB '*[0-9]P[0-9]*';
```

<!-- result -->
Output:

| pseudogene_style_symbols |
|---|
| 6573 |

*1 row.*
<!-- /result -->

## 4. Dates

SQLite stores dates as ISO text (`'2024-03-15'`) and gives you `date()`, `strftime()` and `julianday()` to work with them.

| Function | Example → result |
|---|---|
| `strftime('%Y', d)` | year: `'2024'` |
| `date(d, '+30 days')` | date arithmetic |
| `julianday(a) - julianday(b)` | days between two dates |
| `date('now')` | today |

### a. Gene symbols approved per decade

```sql
SELECT (CAST(strftime('%Y', date_approved) AS INTEGER) / 10) * 10 AS decade,
       COUNT(*) AS n_approved
FROM genes
WHERE date_approved IS NOT NULL
GROUP BY decade
ORDER BY decade;
```

<!-- result -->
Output:

| decade | n_approved |
|---|---|
| 1980 | 845 |
| 1990 | 7000 |
| 2000 | 19546 |
| 2010 | 14168 |
| 2020 | 3917 |

*5 rows.*
<!-- /result -->

### b. How long since a gene record was last modified?

```sql
SELECT symbol,
       date_modified,
       CAST(julianday((SELECT value FROM db_info WHERE key = 'built_on'))
            - julianday(date_modified) AS INTEGER) AS days_before_build
FROM genes
WHERE symbol IN ('TP53', 'BRCA1', 'CFTR', 'GBA1');
```

<!-- result -->
Output:

| symbol | date_modified | days_before_build |
|---|---|---|
| BRCA1 | 2023-03-15 | 1370 |
| CFTR | 2025-10-02 | 438 |
| GBA1 | 2023-01-20 | 1424 |
| TP53 | 2023-01-20 | 1424 |

*4 rows.*
<!-- /result -->

## 5. Exercises

1. Extract the numeric part of every `hgnc_id` for the curated variant genes, as an integer (e.g. `HGNC:1884` → 1884).
2. How many protein-coding genes are on the p arm vs the q arm of chromosome 17?
3. In which year were the most gene symbols approved?

<details>
<summary>Solutions</summary>

```sql
SELECT DISTINCT g.symbol,
       CAST(replace(g.hgnc_id, 'HGNC:', '') AS INTEGER) AS hgnc_number
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id
ORDER BY hgnc_number;
```

<!-- result -->
Output:

| symbol | hgnc_number |
|---|---|
| ABCG2 | 74 |
| ACTN3 | 165 |
| ALDH2 | 404 |
| APOE | 613 |
| BRAF | 1097 |
| CFTR | 1884 |
| CYP2C19 | 2621 |
| CYP2C9 | 2623 |
| CYP2D6 | 2625 |
| F5 | 3542 |

*20 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT CASE WHEN instr(g.location, 'p') > 0 THEN 'p' ELSE 'q' END AS arm,
       COUNT(*) AS n
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
WHERE g.chromosome = '17'
  AND lt.locus_group = 'protein-coding gene'
GROUP BY arm;
```

<!-- result -->
Output:

| arm | n |
|---|---|
| p | 328 |
| q | 813 |

*2 rows.*
<!-- /result -->

```sql
SELECT strftime('%Y', date_approved) AS year, COUNT(*) AS n
FROM genes
WHERE date_approved IS NOT NULL
GROUP BY year
ORDER BY n DESC
LIMIT 1;
```

<!-- result -->
Output:

| year | n |
|---|---|
| 2013 | 3839 |

*1 row.*
<!-- /result -->

</details>

In one line: `substr`, `instr`, `replace`, `||` and `CAST` cover most identifier parsing. Keep dates as ISO text and `strftime` handles the rest.
