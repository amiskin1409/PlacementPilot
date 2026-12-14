CREATE TABLE approved_exports (
 id VARCHAR(64) PRIMARY KEY,
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 analysis VARCHAR(36) NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
 revision INTEGER NOT NULL,
 title TEXT NOT NULL,
 template VARCHAR(20) NOT NULL,
 sections TEXT NOT NULL,
 pdf TEXT NOT NULL,
 created BIGINT NOT NULL
);
CREATE INDEX approved_exports_owner ON approved_exports(student,created);
ALTER TABLE applications ADD COLUMN export_id VARCHAR(64) REFERENCES approved_exports(id) ON DELETE SET NULL;
ALTER TABLE applications ADD COLUMN deadline VARCHAR(10);
ALTER TABLE applications ADD COLUMN interview_date VARCHAR(10);
ALTER TABLE applications ADD COLUMN assessment_date VARCHAR(10);
