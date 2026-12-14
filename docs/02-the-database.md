# The database: human genes from HGNC

> Time: 15 min · Previous: [Getting started](01-getting-started.md) · Next: [Lesson 01](../lessons/part-1-the-vital-few/01-select-and-from.md)

## 1. Why this dataset

I looked at ClinVar, UniProt and Ensembl before settling on HGNC. Those three are either huge or full of nested fields that get in the way of learning. HGNC won for four reasons:

1. It's real and public. The [HGNC](https://www.genenames.org/) complete set is the official list of human gene names, and Ensembl, NCBI, UniProt, ClinVar and OMIM all use it. HGNC puts no restrictions on reuse.
2. It fits on a laptop. The database is one 16 MB file, yet it has 45,000 genes and over 100,000 related rows, which is enough that a careless query feels slow.
3. It's relational in an honest way. One gene has several aliases and proteins, and one family has many genes. You can't avoid joins, which is the point.
4. You'll use it again. Cleaning up gene symbols is a chore that comes up all the time in bioinformatics, so several of the queries in this course are ones you can keep.

On top of HGNC I added a table of 23 well-known human variants (HbS, CFTR F508del, BRAF V600E, the warfarin pharmacogenes) so there is some clinical-style data to practise on. I picked them by hand for teaching. Check any clinical fact in [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) or [dbSNP](https://www.ncbi.nlm.nih.gov/snp/) before you rely on it.

## 2. A 3-minute biology primer

| Term | Meaning | Example |
|---|---|---|
| Gene symbol | Short official name, unique per gene. Can change over time. | `BRCA1`, `GBA1` (was `GBA`) |
| HGNC ID | Permanent ID that never changes, even if the symbol does. Use it as the key. | `HGNC:1100` |
| Alias | Other names people use, often from old papers. Two genes can share an alias. | `p53`, `HER2` |
| Locus type | What kind of gene: protein-coding, non-coding RNA, pseudogene ... | `gene with protein product` |
| Cytogenetic location | Address on the chromosome under a microscope: chromosome, arm (`p` short / `q` long), band. | `17q21.31` |
| Pseudogene | A broken copy of a gene that no longer makes a working protein. | `BRCA1P1` |
| UniProt accession | ID of the protein a gene encodes, in the UniProt database. | `P38398` |
| EC number | Enzyme Commission number, a hierarchical code for what reaction an enzyme catalyses. | `2.7.11.1` |
| MANE Select | One agreed "reference" transcript per protein-coding gene, matched between Ensembl and RefSeq. | `NM_007294.4` |
| rsID | dbSNP's ID for a known genetic variant. | `rs334` |
| HGVS protein change | Standard notation for how a variant changes the protein. | `p.Glu7Val` |
| Germline / somatic | Inherited in every cell / acquired in a tumour. | |

## 3. Schema diagram

```mermaid
erDiagram
    chromosomes ||--o{ genes : "is located on"
    locus_types ||--o{ genes : "classifies"
    genes ||--o{ gene_aliases : "has"
    genes ||--o{ gene_previous_symbols : "was called"
    genes ||--o{ gene_proteins : "encodes"
    genes ||--o{ gene_enzymes : "has EC number"
    genes ||--o{ gene_group_members : "belongs to"
    gene_groups ||--o{ gene_group_members : "contains"
    genes ||--o{ clinical_variants : "carries"

    genes {
        TEXT hgnc_id PK
        TEXT symbol UK
        TEXT name
        INTEGER locus_type_id FK
        TEXT chromosome FK
        TEXT location
        INTEGER entrez_id
        TEXT ensembl_gene_id
        TEXT refseq_accession
        TEXT mane_select_ensembl
        TEXT mane_select_refseq
        TEXT date_approved
        TEXT date_modified
    }
    chromosomes {
        TEXT chromosome PK
        INTEGER sort_order
        TEXT chromosome_type
    }
    locus_types {
        INTEGER locus_type_id PK
        TEXT locus_type
        TEXT locus_group
    }
    gene_aliases {
        TEXT hgnc_id FK
        TEXT alias_symbol
    }
    gene_previous_symbols {
        TEXT hgnc_id FK
        TEXT previous_symbol
    }
    gene_groups {
        INTEGER group_id PK
        TEXT group_name
    }
    gene_group_members {
        TEXT hgnc_id FK
        INTEGER group_id FK
    }
    gene_proteins {
        TEXT hgnc_id FK
        TEXT uniprot_id
    }
    gene_enzymes {
        TEXT hgnc_id FK
        TEXT ec_number
    }
    clinical_variants {
        INTEGER variant_id PK
        TEXT rsid UK
        TEXT hgnc_id FK
        TEXT protein_change
        TEXT legacy_name
        TEXT consequence
        TEXT clinical_significance
        TEXT condition
        TEXT origin
    }
```

`||--o{` means "one to many": one gene has zero or more aliases. `PK` = primary key, `FK` = foreign key, `UK` = unique.

## 4. The tables

### a. `genes` (45,632 rows)

One row per approved human gene. Every other table links to it through `hgnc_id`.

| Column | Example | Notes |
|---|---|---|
| `hgnc_id` | `HGNC:11998` | Primary key. Stable forever. |
| `symbol` | `TP53` | Unique, but can change over time. |
| `name` | `tumor protein p53` | Full name. |
| `locus_type_id` | `1` | Links to `locus_types`. |
| `chromosome` | `17` | Text, because of `X`, `Y`, `MT`. `NULL` for 36 unplaced genes. |
| `location` | `17p13.1` | Cytogenetic band. |
| `entrez_id` | `7157` | NCBI Gene ID. |
| `ensembl_gene_id` | `ENSG00000141510` | Ensembl gene ID. |
| `refseq_accession` | `NM_000546` | RefSeq transcript. |
| `mane_select_ensembl` / `mane_select_refseq` | `ENST00000269305.9` / `NM_000546.6` | Reference transcript (protein-coding genes only). |
| `date_approved`, `date_modified` | `1986-01-01` | ISO dates stored as text. |

### b. `locus_types` (23 rows): what kind of gene

| locus_group | example locus_type values |
|---|---|
| `protein-coding gene` | gene with protein product |
| `non-coding RNA` | RNA, long non-coding · RNA, micro · RNA, transfer · ... |
| `pseudogene` | pseudogene · immunoglobulin pseudogene · ... |
| `other` | readthrough · fragile site · endogenous retrovirus · ... |

### c. `chromosomes` (25 rows): a lookup table

`1`–`22`, `X`, `Y`, `MT`, with a `sort_order` (so `2` sorts before `10`) and a `chromosome_type` (`autosome`, `sex`, `mitochondrial`).

### d. One-to-many tables: `gene_aliases`, `gene_previous_symbols`, `gene_proteins`, `gene_enzymes`

Each row pairs one `hgnc_id` with one value. A gene can have none, one or many.

| Table | Rows | Example |
|---|---|---|
| `gene_aliases` | 44,884 | `HGNC:1100` → `RNF53` |
| `gene_previous_symbols` | 15,901 | `HGNC:4177` → `GBA` |
| `gene_proteins` | 20,379 | `HGNC:1100` → `P38398` |
| `gene_enzymes` | 2,321 | `HGNC:2623` → `1.14.14.51` |

### e. Many-to-many: `gene_groups` (2,347) and `gene_group_members` (36,881)

HGNC sorts genes into families such as *Cyclin dependent kinases* or *Olfactory receptors, family 51*. A gene can be in several groups, and a group holds many genes, so the pairs live in the bridge table `gene_group_members`.

### f. `clinical_variants` (23 rows): curated for teaching

| Column | Example |
|---|---|
| `rsid` | `rs334` |
| `hgnc_id` | `HGNC:4827` (HBB) |
| `protein_change` | `p.Glu7Val` (`NULL` for non-coding variants) |
| `legacy_name` | `HbS (E6V)`, the name used in older papers |
| `consequence` | `missense_variant` (Sequence Ontology term) |
| `clinical_significance` | `pathogenic`, `risk factor`, `drug response`, `trait` |
| `condition` | `Sickle cell disease` |
| `origin` | `germline` or `somatic` |

The HGVS position and the legacy name disagree (`p.Glu7Val` vs `E6V`) because modern HGVS counts the starting methionine and older papers did not. This catches people out when they compare papers.

### g. `db_info`: provenance

Where the data came from and when this file was built:

```sql
SELECT * FROM db_info;
```

## 5. Why is the data split like this?

If everything were in one wide table, BRCA1's name and location would be copied onto every alias, protein and group row. Splitting it means each fact is stored once (this is called *normalisation*). You'll put the pieces back together with joins in [Lesson 05](../lessons/part-1-the-vital-few/05-joins.md).

The full `CREATE TABLE` statements, with comments, are in [`data/schema.sql`](../data/schema.sql).
