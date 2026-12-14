<a id="readme-top"></a>

<!-- Badges -->
[![Lessons check][ci-shield]][ci-url]
[![License: MIT][license-shield]][license-url]
[![SQLite][sqlite-shield]][sqlite-url]
[![Python][python-shield]][python-url]
[![Data: HGNC][hgnc-shield]][hgnc-url]
[![Stars][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]

<br />
<div align="center">
  <a href="https://github.com/khushalsingh999267/sql-for-biological-databases">
    <img src="assets/logo.svg" alt="Logo" width="96" height="96">
  </a>

  <h1 align="center">SQL for Biological Databases</h1>

  <p align="center">
    A free, hands-on SQL course for biologists, taught on a real database of every human gene.
    <br />
    <a href="lessons/part-1-the-vital-few/01-select-and-from.md"><strong>Start Lesson 01 »</strong></a>
    <br />
    <br />
    <a href="docs/02-the-database.md">Explore the database</a>
    &middot;
    <a href="docs/cheatsheet.md">Cheatsheet</a>
    &middot;
    <a href="https://github.com/khushalsingh999267/sql-for-biological-databases/issues/new?labels=bug">Report a mistake</a>
    &middot;
    <a href="https://github.com/khushalsingh999267/sql-for-biological-databases/issues/new?labels=enhancement">Request a lesson</a>
  </p>
</div>

<!-- Table of contents -->
<details>
  <summary>Table of contents</summary>
  <p><a href="#about-the-course">About the course</a></p>
  <ol>
    <li><a href="#1-who-this-is-for">Who this is for</a></li>
    <li><a href="#2-how-the-course-is-ordered">How the course is ordered</a></li>
    <li>
      <a href="#3-course-map">Course map</a>
      <ol type="a">
        <li><a href="#a-start-here">Start here</a></li>
        <li><a href="#b-part-1-the-vital-few">Part 1: the vital few</a></li>
        <li><a href="#c-part-2-power-tools">Part 2: power tools</a></li>
        <li><a href="#d-part-3-building-databases">Part 3: building databases</a></li>
        <li><a href="#e-part-4-capstone">Part 4: capstone</a></li>
      </ol>
    </li>
    <li><a href="#4-how-each-lesson-is-laid-out">How each lesson is laid out</a></li>
    <li><a href="#5-quick-start">Quick start</a></li>
    <li><a href="#6-whats-in-the-database">What's in the database</a></li>
    <li><a href="#7-repository-layout">Repository layout</a></li>
    <li><a href="#8-built-with">Built with</a></li>
    <li><a href="#9-rebuilding-the-database">Rebuilding the database</a></li>
    <li><a href="#10-roadmap">Roadmap</a></li>
    <li><a href="#11-contributing">Contributing</a></li>
    <li><a href="#12-data-sources-and-licence">Data sources and licence</a></li>
    <li><a href="#13-contact">Contact</a></li>
  </ol>
</details>

## About the course

Most SQL tutorials teach you on a made-up shop with customers and orders. That's fine until you open ClinVar or Ensembl and nothing looks familiar. This course uses biological data from the first query.

There are 15 lessons. Every example runs against `data/biodb.sqlite`, a single 16 MB file built from the [HGNC](https://www.genenames.org/) human gene catalogue (45,632 genes with their aliases, families, proteins and enzymes) plus a small table of well-known clinical variants. You don't need a server or an account. Download the file and you can start.

```sql
-- Which genes carry well-known pathogenic variants, and where are they?
SELECT g.symbol, g.location, v.legacy_name, v.condition
FROM clinical_variants AS v
JOIN genes AS g ON v.hgnc_id = g.hgnc_id
WHERE v.clinical_significance = 'pathogenic';
```

| symbol | location | legacy_name | condition |
|---|---|---|---|
| HBB | 11p15.4 | HbS (E6V) | Sickle cell disease |
| CFTR | 7q31.2 | F508del | Cystic fibrosis |
| BRAF | 7q34 | V600E | Melanoma, colorectal and thyroid cancers |
| ... | | | |

By Lesson 05 you'll be able to write that query yourself.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 1. Who this is for

1. Biology and medicine students who have never written SQL.
2. Wet-lab scientists who want to pull data out of Ensembl, UCSC, ClinVar or their own lab database.
3. Programmers moving into bioinformatics who want practice on real biological data.

You don't need any programming background. Each idea is shown on a biological example.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 2. How the course is ordered

I built this around the Pareto principle. A handful of SQL features do most of the everyday work, so those come first and get the most space. Everything after that is ordered by how often I actually reach for it.

| Part | What you learn | Rough share of day-to-day SQL |
|---|---|---|
| 1. The vital few | `SELECT`, `WHERE`, `ORDER BY`, `GROUP BY`, `JOIN` | About 80%. Most questions can be answered after Part 1. |
| 2. Power tools | `CASE`, `NULL` handling, subqueries, CTEs, text and date functions, window functions, set operations | About 15% |
| 3. Building databases | `CREATE TABLE`, constraints, `INSERT`/`UPDATE`/`DELETE`, transactions, indexes, views | About 5% of queries, but you need it once you store your own data |
| 4. Capstone | Eight research questions that combine everything | Practice |

The percentages are my rule of thumb, not a measurement. What matters is the order.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 3. Course map

### a. Start here

| # | Page | What it covers | Time |
|---|---|---|---|
| 0a | [Getting started](docs/01-getting-started.md) | Install a SQL tool and open the database | 10 min |
| 0b | [The database](docs/02-the-database.md) | Biology primer, the tables, and a schema diagram | 15 min |

### b. Part 1: the vital few

| # | Lesson | Example question | Time |
|---|---|---|---|
| 01 | [`SELECT` and `FROM`](lessons/part-1-the-vital-few/01-select-and-from.md) | What does a gene record look like? | 20 min |
| 02 | [Filtering with `WHERE`](lessons/part-1-the-vital-few/02-filtering-with-where.md) | Which genes are on the mitochondrial chromosome? | 30 min |
| 03 | [Sorting, `LIMIT`, `DISTINCT`](lessons/part-1-the-vital-few/03-sorting-limiting-distinct.md) | What are the newest gene symbols? | 20 min |
| 04 | [Aggregation with `GROUP BY`](lessons/part-1-the-vital-few/04-aggregation-group-by.md) | How many genes are on each chromosome? | 35 min |
| 05 | [Joins](lessons/part-1-the-vital-few/05-joins.md) | Which gene groups is BRCA1 in? What is `MLL` called now? | 45 min |
| 06 | [How a query runs](lessons/part-1-the-vital-few/06-anatomy-of-a-query.md) | How do I turn a question into a query? | 25 min |

### c. Part 2: power tools

| # | Lesson | Example question | Time |
|---|---|---|---|
| 07 | [`CASE` and `NULL` handling](lessons/part-2-power-tools/07-case-and-null-handling.md) | Coding vs non-coding genes per chromosome | 25 min |
| 08 | [Subqueries and CTEs](lessons/part-2-power-tools/08-subqueries-and-ctes.md) | Map an old gene list to current symbols | 35 min |
| 09 | [Text and date functions](lessons/part-2-power-tools/09-text-and-date-functions.md) | Split `17q21.31` and `p.Glu7Val` into parts | 30 min |
| 10 | [Window functions](lessons/part-2-power-tools/10-window-functions.md) | Newest genes per chromosome; growth of the catalogue | 35 min |
| 11 | [Set operations](lessons/part-2-power-tools/11-set-operations.md) | Compare two gene lists | 20 min |

### d. Part 3: building databases

| # | Lesson | Example question | Time |
|---|---|---|---|
| 12 | [`CREATE TABLE` and constraints](lessons/part-3-building-databases/12-create-tables-and-constraints.md) | Tables for your own RNA-seq samples | 35 min |
| 13 | [`INSERT`, `UPDATE`, `DELETE`, transactions](lessons/part-3-building-databases/13-insert-update-delete.md) | Load and fix lab results without losing data | 35 min |
| 14 | [Indexes, views and performance](lessons/part-3-building-databases/14-indexes-views-and-performance.md) | Why is this lookup slow? | 30 min |

### e. Part 4: capstone

| # | Lesson | Example question | Time |
|---|---|---|---|
| 15 | [Research questions](lessons/part-4-capstone/15-capstone-research-questions.md) | Gene cards, cleaning gene lists, a genome census, a data audit | 60+ min |

The [cheatsheet](docs/cheatsheet.md) puts the whole course on one page. Budget about 8 hours in total.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 4. How each lesson is laid out

1. Why this matters: the biological problem the feature solves.
2. The idea: the syntax, in plain language.
3. Worked examples, lettered a, b, c. Each query is followed by the output it really produces.
4. Common mistakes.
5. Exercises, with solutions hidden behind a click.
6. A one-line summary.

[`scripts/run_lessons.py`](scripts/run_lessons.py) reruns every query in every lesson and compares it with the printed output. A GitHub Action runs it on each push, so if an output in a lesson is wrong, the check fails.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 5. Quick start

```bash
git clone https://github.com/khushalsingh999267/sql-for-biological-databases.git
cd sql-for-biological-databases
sqlite3 data/biodb.sqlite "SELECT symbol, name, location FROM genes WHERE symbol = 'TP53';"
```

If you'd rather click than type, open `data/biodb.sqlite` in the free [DB Browser for SQLite](https://sqlitebrowser.org/). Python and R setup is in [Getting started](docs/01-getting-started.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 6. What's in the database

```text
chromosomes ──< genes >── locus_types
                  │
   ┌───────────┬──┴────────┬──────────────┬──────────────────┐
   ▼           ▼           ▼              ▼                  ▼
gene_aliases  gene_previous_symbols  gene_proteins  gene_enzymes  clinical_variants
                  │
                  ▼
        gene_group_members >── gene_groups
```

| Table | Rows | Contents |
|---|---:|---|
| `genes` | 45,632 | Every approved human gene: symbol, name, type, location, Ensembl, NCBI and RefSeq IDs |
| `gene_aliases` | 44,884 | Other symbols people use (`p53`, `HER2`) |
| `gene_previous_symbols` | 15,901 | Old symbols (`GBA` is now `GBA1`, `MLL` is now `KMT2A`) |
| `gene_groups` / `gene_group_members` | 2,347 / 36,881 | Gene families and who is in them |
| `gene_proteins` | 20,379 | UniProt accessions |
| `gene_enzymes` | 2,321 | Enzyme Commission (EC) numbers |
| `locus_types` | 23 | Protein-coding, lncRNA, miRNA, pseudogene and so on |
| `chromosomes` | 25 | 1 to 22, X, Y and MT, with a sort order |
| `clinical_variants` | 23 | Hand-picked variants such as HbS, F508del, BRAF V600E and CYP2C9*2 |

The [database guide](docs/02-the-database.md) has the full column list and an ER diagram.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 7. Repository layout

```text
sql-for-biological-databases/
├── README.md
├── data/
│   ├── biodb.sqlite             the database, ready to use
│   ├── schema.sql               CREATE TABLE statements with comments
│   └── curated/clinical_variants.csv
├── docs/
│   ├── 01-getting-started.md
│   ├── 02-the-database.md
│   └── cheatsheet.md
├── lessons/
│   ├── part-1-the-vital-few/
│   ├── part-2-power-tools/
│   ├── part-3-building-databases/
│   └── part-4-capstone/
└── scripts/
    ├── build_database.py        rebuilds biodb.sqlite from HGNC
    └── run_lessons.py           runs and checks every lesson query
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 8. Built with

[![SQLite][sqlite-shield]][sqlite-url] [![Python][python-shield]][python-url] [![GitHub Actions][gha-shield]][gha-url]

1. SQLite holds the course database. It ships with Python and runs on every OS.
2. Python, standard library only, builds the database and checks the lessons.
3. GitHub Actions reruns every lesson query on each push.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 9. Rebuilding the database

The database is already in the repo. To rebuild it from the latest HGNC release:

```bash
python scripts/build_database.py        # download HGNC and build data/biodb.sqlite
python scripts/run_lessons.py --update  # refresh the outputs printed in the lessons
python scripts/run_lessons.py           # check every query, same as CI
```

HGNC updates weekly, so counts will shift a little after a rebuild.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 10. Roadmap

1. Course content
    - [x] Part 1: the vital few (Lessons 01 to 06)
    - [x] Part 2: power tools (Lessons 07 to 11)
    - [x] Part 3: building databases (Lessons 12 to 14)
    - [x] Part 4: capstone (Lesson 15)
2. Ideas for later
    - [ ] A second database built from ClinVar variant summaries
    - [ ] A Jupyter notebook version of each lesson
    - [ ] A short quiz at the end of each part
    - [ ] Notes on PostgreSQL and DuckDB differences

See the [open issues](https://github.com/khushalsingh999267/sql-for-biological-databases/issues) for requests and known problems.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 11. Contributing

Found a mistake, or want a lesson on something I skipped? Issues and pull requests are welcome.

1. Fork the repo.
2. Create a branch (`git checkout -b fix/lesson-05-typo`).
3. Edit the lesson, then run `python scripts/run_lessons.py --update` so the printed outputs stay in sync.
4. Run `python scripts/run_lessons.py` and make sure it says OK.
5. Open a pull request.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 12. Data sources and licence

1. HGNC complete set from the HUGO Gene Nomenclature Committee, downloaded 2026-12-14. HGNC makes its data available without restriction. Citation: Seal RL et al. "Genenames.org: the HGNC resources in 2023." Nucleic Acids Research 51, D1003-D1009 (2023).
2. `clinical_variants.csv` is a hand-picked teaching list of widely published variants. It is not a clinical resource. Check anything clinical in [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/), [dbSNP](https://www.ncbi.nlm.nih.gov/snp/) or [PharmGKB](https://www.pharmgkb.org/).
3. Course text and code are under the [MIT License](LICENSE).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## 13. Contact

Khushal, [@khushalsingh999267](https://github.com/khushalsingh999267)

Project link: <https://github.com/khushalsingh999267/sql-for-biological-databases>

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- Reference-style links for the badges -->
[ci-shield]: https://img.shields.io/github/actions/workflow/status/khushalsingh999267/sql-for-biological-databases/check-lessons.yml?branch=main&label=lessons%20check&style=for-the-badge
[ci-url]: https://github.com/khushalsingh999267/sql-for-biological-databases/actions/workflows/check-lessons.yml
[license-shield]: https://img.shields.io/badge/license-MIT-blue?style=for-the-badge
[license-url]: LICENSE
[sqlite-shield]: https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white
[sqlite-url]: https://sqlite.org/
[python-shield]: https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white
[python-url]: https://www.python.org/
[gha-shield]: https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white
[gha-url]: https://github.com/features/actions
[hgnc-shield]: https://img.shields.io/badge/data-HGNC-0f3b57?style=for-the-badge
[hgnc-url]: https://www.genenames.org/
[stars-shield]: https://img.shields.io/github/stars/khushalsingh999267/sql-for-biological-databases?style=for-the-badge
[stars-url]: https://github.com/khushalsingh999267/sql-for-biological-databases/stargazers
[issues-shield]: https://img.shields.io/github/issues/khushalsingh999267/sql-for-biological-databases?style=for-the-badge
[issues-url]: https://github.com/khushalsingh999267/sql-for-biological-databases/issues
