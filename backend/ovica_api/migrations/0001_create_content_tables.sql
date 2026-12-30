-- Educational content only. Never health records.
-- "retired_at" is set when content is withdrawn. The row stays in the table,
-- and the API stops showing it.

CREATE TABLE ovica_content.sources (
    id text PRIMARY KEY,
    publisher text NOT NULL,
    title text NOT NULL,
    url text NOT NULL,
    condition_name text NOT NULL,
    page_date text NOT NULL,
    checked_on date NOT NULL,
    attribution text,
    retired_at timestamptz
);

CREATE TABLE ovica_content.articles (
    slug text PRIMARY KEY,
    title text NOT NULL,
    summary text NOT NULL,
    written_on date NOT NULL,
    position integer NOT NULL,
    retired_at timestamptz
);

CREATE TABLE ovica_content.passages (
    id text PRIMARY KEY,
    article_slug text NOT NULL REFERENCES ovica_content.articles,
    heading text NOT NULL,
    text text NOT NULL,
    position integer NOT NULL,
    retired_at timestamptz
);

CREATE TABLE ovica_content.passage_sources (
    passage_id text NOT NULL REFERENCES ovica_content.passages,
    source_id text NOT NULL REFERENCES ovica_content.sources,
    section text NOT NULL,
    position integer NOT NULL,
    retired_at timestamptz,
    PRIMARY KEY (passage_id, source_id, section)
);
