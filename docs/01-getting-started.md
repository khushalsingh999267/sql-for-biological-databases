# Getting started

> Time: 10 min · Next: [The database](02-the-database.md)

You need two things: the database file and something to run SQL in. The whole database is one file, `data/biodb.sqlite`, about 16 MB.

## 1. Get the files

```bash
git clone https://github.com/khushalsingh999267/sql-for-biological-databases.git
cd sql-for-biological-databases
```

No git? Use the green Code button on GitHub, choose Download ZIP, and unzip it.

## 2. Pick a tool

Any of these works. If you're not sure, use DB Browser (option a).

### a. DB Browser for SQLite

This is the one I'd give a first-time user. It's free and point-and-click.

1. Download it from <https://sqlitebrowser.org/> (Windows, macOS, Linux).
2. Choose Open Database and pick `data/biodb.sqlite`.
3. Go to the Execute SQL tab, paste a query, and press the play button or `Ctrl+Enter`.
4. The Database Structure tab lists every table and column. Keep it open next to [the database guide](02-the-database.md).

> Lessons 12 to 14 change data. Before you start them, copy `biodb.sqlite` to `practice.sqlite` and open the copy. Or close DB Browser without clicking Write Changes.

### b. The `sqlite3` command-line shell

It comes with macOS and most Linux systems. On Windows, download "sqlite-tools" from <https://sqlite.org/download.html>.

```bash
sqlite3 data/biodb.sqlite
```

A few settings make the output readable:

```text
.headers on          -- show column names
.mode box            -- draw tables (or .mode column / .mode csv)
.tables              -- list tables
.schema genes        -- show how a table was created
.read file.sql       -- run a file of SQL
.quit                -- leave
```

Type SQL, end it with `;`, and press Enter.

### c. Python

`sqlite3` is part of the standard library, so there is nothing to install.

```python
import sqlite3

con = sqlite3.connect("data/biodb.sqlite")
for row in con.execute("SELECT symbol, name FROM genes WHERE symbol LIKE 'BRCA%'"):
    print(row)

# With pandas (pip install pandas):
import pandas as pd
df = pd.read_sql("SELECT chromosome, COUNT(*) AS n FROM genes GROUP BY chromosome", con)
print(df.head())
```

### d. R

```r
# install.packages(c("DBI", "RSQLite"))
library(DBI)
con <- dbConnect(RSQLite::SQLite(), "data/biodb.sqlite")
dbGetQuery(con, "SELECT symbol, name FROM genes WHERE symbol LIKE 'BRCA%'")
dbDisconnect(con)
```

### e. VS Code

Install the SQLite Viewer extension, or SQLTools with its SQLite driver, and open `data/biodb.sqlite`.

## 3. Check that it works

Run this:

```sql
SELECT hgnc_id, symbol, name, location
FROM genes
WHERE symbol = 'TP53';
```

You should get one row:

| hgnc_id | symbol | name | location |
|---|---|---|---|
| HGNC:11998 | TP53 | tumor protein p53 | 17p13.1 |

If you do, read [the database guide](02-the-database.md) and then start [Lesson 01](../lessons/part-1-the-vital-few/01-select-and-from.md).

## 4. Optional: rebuild the database yourself

You don't need to do this. The repo already contains the database. It's worth a look if you want the latest HGNC data, or you're curious how a raw download becomes a set of tables.

```bash
python scripts/build_database.py        # downloads HGNC (about 17 MB) and rebuilds data/biodb.sqlite
python scripts/run_lessons.py --update  # refresh the outputs printed in the lessons
```

You need Python 3.9 or newer and no extra packages. HGNC updates weekly, so some numbers in the lessons will change after a rebuild.
