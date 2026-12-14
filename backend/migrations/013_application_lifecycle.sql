-- Phase 10: richer application tracking (backward compatible).
ALTER TABLE applications ADD COLUMN next_step TEXT NOT NULL DEFAULT '';
ALTER TABLE applications ADD COLUMN next_date VARCHAR(20);
ALTER TABLE applications ADD COLUMN resume_ref VARCHAR(200) NOT NULL DEFAULT '';

CREATE TABLE application_events (
 id VARCHAR(36) PRIMARY KEY,
 application VARCHAR(36) NOT NULL REFERENCES applications(id),
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 status VARCHAR(32) NOT NULL,
 previous VARCHAR(32),
 note TEXT NOT NULL DEFAULT '',
 created BIGINT NOT NULL
);
CREATE INDEX application_events_by_application ON application_events(application);
CREATE INDEX application_events_by_student ON application_events(student);
