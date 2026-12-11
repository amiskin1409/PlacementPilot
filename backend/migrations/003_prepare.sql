CREATE TABLE analysis_reviews (
 analysis VARCHAR(36) NOT NULL REFERENCES analyses(id),
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 revision INTEGER NOT NULL,
 provider VARCHAR(20) NOT NULL,
 payload TEXT NOT NULL,
 created BIGINT NOT NULL,
 PRIMARY KEY (analysis, revision)
);
CREATE INDEX analysis_reviews_by_student ON analysis_reviews(student);

CREATE TABLE imported_jobs (
 id VARCHAR(120) PRIMARY KEY,
 source VARCHAR(40) NOT NULL,
 payload TEXT NOT NULL,
 fetched BIGINT NOT NULL
);
CREATE INDEX imported_jobs_by_source ON imported_jobs(source);
