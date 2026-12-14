-- Phase 8: user-scoped manual opportunities and per-student search preferences.
CREATE TABLE opportunities (
 id VARCHAR(120) PRIMARY KEY,
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 provider VARCHAR(40) NOT NULL,
 external_id VARCHAR(120) NOT NULL,
 payload TEXT NOT NULL,
 created BIGINT NOT NULL,
 updated BIGINT NOT NULL
);
CREATE INDEX opportunities_by_student ON opportunities(student);

CREATE TABLE job_preferences (
 student VARCHAR(36) PRIMARY KEY REFERENCES students(id),
 payload TEXT NOT NULL,
 updated BIGINT NOT NULL
);
