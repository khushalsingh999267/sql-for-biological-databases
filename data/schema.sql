-- =====================================================================
--  biodb.sqlite : a teaching database of human genes
--  Built from the HGNC complete set + a curated list of famous variants.
--  Every table below is explained in docs/02-the-database.md
-- =====================================================================

-- Lookup table: the 25 human chromosomes in their natural order.
CREATE TABLE chromosomes (
    chromosome       TEXT PRIMARY KEY,          -- '1'..'22', 'X', 'Y', 'MT'
    sort_order       INTEGER NOT NULL UNIQUE,   -- 1..25, so 2 sorts before 10
    chromosome_type  TEXT NOT NULL
        CHECK (chromosome_type IN ('autosome', 'sex', 'mitochondrial'))
);

-- Lookup table: what kind of gene is it?
CREATE TABLE locus_types (
    locus_type_id  INTEGER PRIMARY KEY,
    locus_type     TEXT NOT NULL UNIQUE,  -- e.g. 'gene with protein product'
    locus_group    TEXT NOT NULL          -- e.g. 'protein-coding gene'
);

-- The central table: one row per approved human gene.
CREATE TABLE genes (
    hgnc_id              TEXT PRIMARY KEY,      -- stable ID, e.g. 'HGNC:1100'
    symbol               TEXT NOT NULL UNIQUE,  -- e.g. 'BRCA1'
    name                 TEXT NOT NULL,         -- e.g. 'BRCA1 DNA repair associated'
    locus_type_id        INTEGER NOT NULL REFERENCES locus_types(locus_type_id),
    chromosome           TEXT REFERENCES chromosomes(chromosome),  -- NULL if unplaced
    location             TEXT,                  -- cytogenetic band, e.g. '17q21.31'
    entrez_id            INTEGER,               -- NCBI Gene ID
    ensembl_gene_id      TEXT,                  -- e.g. 'ENSG00000012048'
    refseq_accession     TEXT,                  -- e.g. 'NM_007294'
    mane_select_ensembl  TEXT,                  -- MANE Select transcript (Ensembl)
    mane_select_refseq   TEXT,                  -- MANE Select transcript (RefSeq)
    date_approved        TEXT,                  -- ISO date 'YYYY-MM-DD'
    date_modified        TEXT
);

-- One gene can have many alternative symbols (one-to-many).
CREATE TABLE gene_aliases (
    hgnc_id       TEXT NOT NULL REFERENCES genes(hgnc_id),
    alias_symbol  TEXT NOT NULL,
    PRIMARY KEY (hgnc_id, alias_symbol)
);

-- Symbols the gene used to have before being renamed (one-to-many).
CREATE TABLE gene_previous_symbols (
    hgnc_id          TEXT NOT NULL REFERENCES genes(hgnc_id),
    previous_symbol  TEXT NOT NULL,
    PRIMARY KEY (hgnc_id, previous_symbol)
);

-- Families/groups of genes, e.g. 'Kinases' or 'Ring finger proteins'.
CREATE TABLE gene_groups (
    group_id    INTEGER PRIMARY KEY,
    group_name  TEXT NOT NULL
);

-- Bridge table: a gene can be in many groups and a group has many genes
-- (many-to-many).
CREATE TABLE gene_group_members (
    hgnc_id   TEXT NOT NULL REFERENCES genes(hgnc_id),
    group_id  INTEGER NOT NULL REFERENCES gene_groups(group_id),
    PRIMARY KEY (hgnc_id, group_id)
);

-- UniProt protein accessions encoded by each gene.
CREATE TABLE gene_proteins (
    hgnc_id     TEXT NOT NULL REFERENCES genes(hgnc_id),
    uniprot_id  TEXT NOT NULL,             -- e.g. 'P38398'
    PRIMARY KEY (hgnc_id, uniprot_id)
);

-- Enzyme Commission (EC) numbers for genes that encode enzymes.
CREATE TABLE gene_enzymes (
    hgnc_id    TEXT NOT NULL REFERENCES genes(hgnc_id),
    ec_number  TEXT NOT NULL,              -- e.g. '2.7.11.1'
    PRIMARY KEY (hgnc_id, ec_number)
);

-- A small, curated set of well-known human variants (for teaching).
CREATE TABLE clinical_variants (
    variant_id             INTEGER PRIMARY KEY,
    rsid                   TEXT NOT NULL UNIQUE,   -- dbSNP ID, e.g. 'rs334'
    hgnc_id                TEXT NOT NULL REFERENCES genes(hgnc_id),
    protein_change         TEXT,                   -- HGVS, e.g. 'p.Glu7Val'
    legacy_name            TEXT,                   -- name used in papers, e.g. 'F508del'
    consequence            TEXT NOT NULL,          -- Sequence Ontology term
    clinical_significance  TEXT NOT NULL,
    condition              TEXT NOT NULL,
    origin                 TEXT NOT NULL CHECK (origin IN ('germline', 'somatic'))
);

-- Where the data came from and when it was built.
CREATE TABLE db_info (
    key    TEXT PRIMARY KEY,
    value  TEXT
);

CREATE INDEX idx_genes_chromosome    ON genes(chromosome);
CREATE INDEX idx_genes_locus_type    ON genes(locus_type_id);
CREATE INDEX idx_aliases_symbol      ON gene_aliases(alias_symbol);
CREATE INDEX idx_prev_symbol         ON gene_previous_symbols(previous_symbol);
CREATE INDEX idx_group_members_group ON gene_group_members(group_id);
CREATE INDEX idx_proteins_uniprot    ON gene_proteins(uniprot_id);
