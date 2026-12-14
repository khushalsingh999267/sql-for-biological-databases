# Lesson 05: Combining tables with `JOIN`

> Part 1, The Vital Few · Time: 45 min · Previous: [Lesson 04](04-aggregation-group-by.md) · Next: [Lesson 06, How a query really runs](06-anatomy-of-a-query.md)

## 1. Why this matters

The data in this database is split across tables on purpose. A variant row stores its gene's `hgnc_id`, but the symbol and chromosome live in `genes`. Proteins, aliases and gene families each have their own table. A join puts them back together. I'd rank joins second only to `WHERE` for how often you'll use them, and they're where most beginners get stuck, so take this lesson slowly.

Why not one big table? BRCA1's name and location would then be copied onto every alias, protein and variant row, and a typo fix would mean editing dozens of rows. Splitting data into related tables (called normalisation) stores each fact once. See the [schema diagram](../../docs/02-the-database.md).

## 2. Keys: how tables point at each other

1. A primary key uniquely identifies each row: `genes.hgnc_id`.
2. A foreign key is a column that stores another table's primary key: `clinical_variants.hgnc_id` points to `genes.hgnc_id`.

A join matches rows where those keys are equal.

```sql norun
SELECT ...
FROM   table_a AS a
JOIN   table_b AS b
       ON a.key = b.key;     -- the matching rule
```

`AS a` gives each table a short alias, so you can write `a.symbol` instead of `table_a.symbol`. When two tables share a column name (like `hgnc_id`), you must say which one you mean.

## 3. Worked examples

### a. `INNER JOIN`, variants with their gene

```sql
SELECT v.rsid,
       g.symbol,
       g.location,
       v.legacy_name,
       v.condition
FROM clinical_variants AS v
JOIN genes AS g
  ON v.hgnc_id = g.hgnc_id
ORDER BY g.symbol;
```

<!-- result -->
Output:

| rsid | symbol | location | legacy_name | condition |
|---|---|---|---|---|
| rs2231142 | ABCG2 | 4q22.1 | Q141K | Gout and high serum urate |
| rs1815739 | ACTN3 | 11q13.2 | R577X | Muscle performance (sprint vs endurance) |
| rs671 | ALDH2 | 12q24.12 | ALDH2*2 (E487K) | Alcohol flushing reaction |
| rs429358 | APOE | 19q13.32 | APOE e4 (C112R) | Alzheimer disease |
| rs7412 | APOE | 19q13.32 | APOE e2 (R158C) | Hyperlipoproteinemia type III |
| rs113488022 | BRAF | 7q34 | V600E | Melanoma, colorectal and thyroid cancers |
| rs113993960 | CFTR | 7q31.2 | F508del | Cystic fibrosis |
| rs75527207 | CFTR | 7q31.2 | G551D | Cystic fibrosis |
| rs4244285 | CYP2C19 | 10q23.33 | CYP2C19*2 | Clopidogrel response |
| rs1799853 | CYP2C9 | 10q23.33 | CYP2C9*2 | Warfarin dose requirement |

*23 rows; first 10 shown.*
<!-- /result -->

`JOIN` on its own means `INNER JOIN`: keep only rows that have a match on both sides.

### b. Joining a lookup table

Replace the cryptic `locus_type_id` with something readable, then count:

```sql
SELECT lt.locus_group,
       lt.locus_type,
       COUNT(*) AS n_genes
FROM genes AS g
JOIN locus_types AS lt
  ON g.locus_type_id = lt.locus_type_id
GROUP BY lt.locus_group, lt.locus_type
ORDER BY n_genes DESC
LIMIT 8;
```

<!-- result -->
Output:

| locus_group | locus_type | n_genes |
|---|---|---|
| protein-coding gene | gene with protein product | 19300 |
| pseudogene | pseudogene | 14459 |
| non-coding RNA | RNA, long non-coding | 7291 |
| non-coding RNA | RNA, micro | 1912 |
| non-coding RNA | RNA, transfer | 591 |
| non-coding RNA | RNA, small nucleolar | 568 |
| other | immunoglobulin gene | 230 |
| other | T cell receptor gene | 205 |

*8 rows.*
<!-- /result -->

Now the filter from Lesson 02 can use the type's name instead of a bare number:

```sql
SELECT g.symbol, g.name
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
WHERE lt.locus_type = 'RNA, micro'
  AND g.chromosome = '13'
ORDER BY g.symbol;
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| MIR1267 | microRNA 1267 |
| MIR1297 | microRNA 1297 |
| MIR15A | microRNA 15a |
| MIR16-1 | microRNA 16-1 |
| MIR17 | microRNA 17 |
| MIR18A | microRNA 18a |
| MIR19A | microRNA 19a |
| MIR19B1 | microRNA 19b-1 |
| MIR20A | microRNA 20a |
| MIR2276 | microRNA 2276 |

*40 rows; first 10 shown.*
<!-- /result -->

### c. Three tables, many-to-many

A gene can belong to many gene groups and a group has many genes. The bridge table `gene_group_members` holds the pairs. To go from a gene to its group names you hop through it:

```text
genes ──< gene_group_members >── gene_groups
```

```sql
SELECT g.symbol, gg.group_name
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id  = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE g.symbol = 'BRCA1';
```

<!-- result -->
Output:

| symbol | group_name |
|---|---|
| BRCA1 | Ring finger proteins |
| BRCA1 | FA complementation groups |
| BRCA1 | Protein phosphatase 1 regulatory subunits |
| BRCA1 | BRCA1 A complex |
| BRCA1 | BRCA1 B complex |
| BRCA1 | BRCA1 C complex |

*6 rows.*
<!-- /result -->

And the other direction, every member of the cyclin-dependent kinase group:

```sql
SELECT g.symbol, g.name, g.location
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
JOIN genes              AS g ON m.hgnc_id   = g.hgnc_id
WHERE gg.group_name = 'Cyclin dependent kinases'
ORDER BY g.symbol;
```

<!-- result -->
Output:

| symbol | name | location |
|---|---|---|
| CDK1 | cyclin dependent kinase 1 | 10q21.2 |
| CDK10 | cyclin dependent kinase 10 | 16q24.3 |
| CDK11A | cyclin dependent kinase 11A | 1p36.33 |
| CDK11B | cyclin dependent kinase 11B | 1p36.33 |
| CDK12 | cyclin dependent kinase 12 | 17q12 |
| CDK13 | cyclin dependent kinase 13 | 7p14.1 |
| CDK14 | cyclin dependent kinase 14 | 7q21.13 |
| CDK15 | cyclin dependent kinase 15 | 2q33.1 |
| CDK16 | cyclin dependent kinase 16 | Xp11.3 |
| CDK17 | cyclin dependent kinase 17 | 12q23.1 |

*21 rows; first 10 shown.*
<!-- /result -->

### d. `LEFT JOIN`, keep rows without a match

`LEFT JOIN` keeps every row from the left table, filling the right side with `NULL` when there is no match. Use it whenever "missing" is a meaningful answer.

Which of these genes have a UniProt protein? `MIR21` is a microRNA gene, so it encodes no protein:

```sql
SELECT g.symbol, p.uniprot_id
FROM genes AS g
LEFT JOIN gene_proteins AS p ON g.hgnc_id = p.hgnc_id
WHERE g.symbol IN ('TP53', 'INS', 'MIR21', 'XIST', 'HBB');
```

<!-- result -->
Output:

| symbol | uniprot_id |
|---|---|
| HBB | P68871 |
| INS | P01308 |
| MIR21 | NULL |
| TP53 | P04637 |
| XIST | NULL |

*5 rows.*
<!-- /result -->

Compare with an inner join: genes without a protein simply vanish.

```sql
SELECT g.symbol, p.uniprot_id
FROM genes AS g
JOIN gene_proteins AS p ON g.hgnc_id = p.hgnc_id
WHERE g.symbol IN ('TP53', 'INS', 'MIR21', 'XIST', 'HBB');
```

<!-- result -->
Output:

| symbol | uniprot_id |
|---|---|
| HBB | P68871 |
| INS | P01308 |
| TP53 | P04637 |

*3 rows.*
<!-- /result -->

### e. The anti-join, "find what's missing"

`LEFT JOIN` + `WHERE right_side IS NULL` finds rows with no match. Protein-coding genes that have no UniProt accession in HGNC (worth investigating: data gaps are findings too):

```sql
SELECT g.symbol, g.name
FROM genes AS g
JOIN locus_types AS lt ON g.locus_type_id = lt.locus_type_id
LEFT JOIN gene_proteins AS p ON g.hgnc_id = p.hgnc_id
WHERE lt.locus_group = 'protein-coding gene'
  AND p.uniprot_id IS NULL
ORDER BY g.symbol
LIMIT 10;
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| APOBEC3A_B | APOBEC3A and APOBEC3B deletion hybrid |
| BLACAT1 | BLACAT1 overlapping LEMD1 locus |
| C4A_2 | complement component 4A (Chido/Rodgers blood group), copy 2 |
| CNTNAP3C | contactin associated protein family member 3C |
| DDX11L13 | DEAD/H-box helicase 11 like 13 |
| IGH | immunoglobulin heavy locus |
| IGK | immunoglobulin kappa locus |
| IGL | immunoglobulin lambda locus |
| KANGD1 | kanga transposable element derived 1 |
| LRRC74BNL | LRRC74B N-terminal like |

*10 rows.*
<!-- /result -->

### f. Join, then group

The ten biggest gene families:

```sql
SELECT gg.group_name, COUNT(*) AS n_genes
FROM gene_groups AS gg
JOIN gene_group_members AS m ON gg.group_id = m.group_id
GROUP BY gg.group_id, gg.group_name
ORDER BY n_genes DESC
LIMIT 10;
```

<!-- result -->
Output:

| group_name | n_genes |
|---|---|
| Antisense RNAs | 3182 |
| Long independently transcribed non-coding RNAs | 2397 |
| MicroRNAs | 1465 |
| MicroRNA protein coding host genes | 850 |
| Zinc fingers C2H2-type | 784 |
| Divergent transcripts | 778 |
| Long non-coding RNAs with non-systematic symbols | 540 |
| Cytoplasmic transfer RNAs | 428 |
| CD molecules | 394 |
| KRAB domain containing | 373 |

*10 rows.*
<!-- /result -->

### g. Resolving an old or alternative gene symbol

Papers use old names. `GBA` was renamed `GBA1` in 2022 and `MLL` became `KMT2A`. Look the old symbol up in `gene_previous_symbols` to find the current name:

```sql
SELECT 'MLL' AS searched, g.symbol AS current_symbol, g.name
FROM gene_previous_symbols AS ps
JOIN genes AS g ON ps.hgnc_id = g.hgnc_id
WHERE ps.previous_symbol = 'MLL';
```

<!-- result -->
Output:

| searched | current_symbol | name |
|---|---|---|
| MLL | KMT2A | lysine methyltransferase 2A |

*1 row.*
<!-- /result -->

Aliases can be ambiguous. The alias `ASP` belongs to several different genes. This is a classic way gene lists get corrupted:

```sql
SELECT a.alias_symbol, g.symbol, g.name
FROM gene_aliases AS a
JOIN genes AS g ON a.hgnc_id = g.hgnc_id
WHERE a.alias_symbol = 'ASP';
```

<!-- result -->
Output:

| alias_symbol | symbol | name |
|---|---|---|
| ASP | A1CF | APOBEC1 complementation factor |
| ASP | ASIP | agouti signaling protein |
| ASP | ASPA | aspartoacylase |
| ASP | ASPM | assembly factor for spindle microtubules |
| ASP | ATG5 | autophagy related 5 |
| ASP | ROPN1L | rhophilin associated tail protein 1 like |
| ASP | TMPRSS11D | transmembrane serine protease 11D |

*7 rows.*
<!-- /result -->

## 4. Join types at a glance

| Join | Keeps |
|---|---|
| `INNER JOIN` (`JOIN`) | only rows matched in both tables |
| `LEFT JOIN` | all rows from the left table, matched or not |
| `RIGHT JOIN` | all rows from the right table (SQLite 3.39+; just swap the tables and use `LEFT`) |
| `FULL OUTER JOIN` | all rows from both (SQLite 3.39+) |
| `CROSS JOIN` | every combination; rarely what you want |

## 5. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting the `ON` condition | Every row pairs with every row (45,632 x 23 = over a million rows) | Always write `ON` |
| `ambiguous column name: hgnc_id` | Two tables share the name | Prefix with the alias: `g.hgnc_id` |
| Putting a right-table filter in `WHERE` after a `LEFT JOIN` | The `NULL` rows are filtered out, turning it into an inner join | Put that filter in the `ON` clause |
| Counting after joining to a one-to-many table | Rows multiply, counts inflate | Count `DISTINCT` keys, or aggregate before joining |

## 6. Exercises

1. List every clinical variant with the gene symbol and the gene's chromosome, sorted by chromosome's natural order. *(Hint: join `chromosomes` too.)*
2. Show the UniProt accession(s) for `CFTR`, `HBB` and `APOE`.
3. Which gene groups is `KRAS` in?
4. Find genes on chromosome Y that have no gene-group membership. Show 10.

<details>
<summary>Solutions</summary>

```sql
SELECT v.rsid, g.symbol, g.chromosome, v.legacy_name
FROM clinical_variants AS v
JOIN genes       AS g ON v.hgnc_id    = g.hgnc_id
JOIN chromosomes AS c ON g.chromosome = c.chromosome
ORDER BY c.sort_order, g.symbol;
```

<!-- result -->
Output:

| rsid | symbol | chromosome | legacy_name |
|---|---|---|---|
| rs6025 | F5 | 1 | Factor V Leiden (R506Q) |
| rs76763715 | GBA1 | 1 | N370S |
| rs1801133 | MTHFR | 1 | C677T |
| rs4988235 | MCM6 | 2 | LCT -13910C>T |
| rs2231142 | ABCG2 | 4 | Q141K |
| rs1800562 | HFE | 6 | C282Y |
| rs113488022 | BRAF | 7 | V600E |
| rs113993960 | CFTR | 7 | F508del |
| rs75527207 | CFTR | 7 | G551D |
| rs4244285 | CYP2C19 | 10 | CYP2C19*2 |

*23 rows; first 10 shown.*
<!-- /result -->

```sql
SELECT g.symbol, p.uniprot_id
FROM genes AS g
JOIN gene_proteins AS p ON g.hgnc_id = p.hgnc_id
WHERE g.symbol IN ('CFTR', 'HBB', 'APOE');
```

<!-- result -->
Output:

| symbol | uniprot_id |
|---|---|
| APOE | P02649 |
| CFTR | P13569 |
| HBB | P68871 |

*3 rows.*
<!-- /result -->

```sql
SELECT gg.group_name
FROM genes AS g
JOIN gene_group_members AS m  ON g.hgnc_id  = m.hgnc_id
JOIN gene_groups        AS gg ON m.group_id = gg.group_id
WHERE g.symbol = 'KRAS';
```

<!-- result -->
Output:

| group_name |
|---|
| RAS type GTPase family |

*1 row.*
<!-- /result -->

```sql
SELECT g.symbol, g.name
FROM genes AS g
LEFT JOIN gene_group_members AS m ON g.hgnc_id = m.hgnc_id
WHERE g.chromosome = 'Y'
  AND m.hgnc_id IS NULL
ORDER BY g.symbol
LIMIT 10;
```

<!-- result -->
Output:

| symbol | name |
|---|---|
| ACTG1P11 | actin gamma 1 pseudogene 11 |
| ACTG1P2 | actin gamma 1 pseudogene 2 |
| ACTR3BP1 | ACTR3B pseudogene 1 |
| AGKP1 | AGK pseudogene 1 |
| AGPAT5P1 | 1-acylglycerol-3-phosphate O-acyltransferase 5 pseudogene 1 |
| ANKRD20A6P | ankyrin repeat domain 20 family member A6, pseudogene |
| ANKRD36P1 | ankyrin repeat domain 36 pseudogene 1 |
| ANOS2P | anosmin 2, pseudogene |
| ARSDP1 | arylsulfatase D pseudogene 1 |
| ARSFP1 | arylsulfatase F pseudogene 1 |

*10 rows.*
<!-- /result -->

</details>

In one line: a join matches rows on keys. `JOIN` keeps only the matches. `LEFT JOIN` keeps every row from the left table and fills the gaps with `NULL`.
