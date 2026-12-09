CREATE TABLE roadmaps (
 id VARCHAR(36) PRIMARY KEY,
 analysis VARCHAR(36) NOT NULL REFERENCES analyses(id),
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 role VARCHAR(80) NOT NULL,
 hours_per_week INTEGER NOT NULL,
 target_date VARCHAR(20),
 plan TEXT NOT NULL,
 revision INTEGER NOT NULL DEFAULT 0,
 created BIGINT NOT NULL
);
CREATE INDEX roadmaps_by_analysis ON roadmaps(analysis);
CREATE INDEX roadmaps_by_student ON roadmaps(student);

CREATE TABLE attempts (
 id VARCHAR(36) PRIMARY KEY,
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 role VARCHAR(80) NOT NULL,
 sections TEXT NOT NULL,
 questions TEXT NOT NULL,
 answers TEXT NOT NULL DEFAULT '{}',
 started BIGINT NOT NULL,
 deadline BIGINT NOT NULL,
 submitted BIGINT,
 score REAL,
 total INTEGER NOT NULL,
 result TEXT,
 status VARCHAR(20) NOT NULL DEFAULT 'active'
);
CREATE INDEX attempts_by_student ON attempts(student);

CREATE TABLE saved_jobs (
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 job VARCHAR(64) NOT NULL,
 saved BIGINT NOT NULL,
 PRIMARY KEY (student, job)
);

CREATE TABLE applications (
 id VARCHAR(36) PRIMARY KEY,
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 job VARCHAR(64) NOT NULL,
 company TEXT NOT NULL,
 role TEXT NOT NULL,
 location TEXT,
 status VARCHAR(20) NOT NULL DEFAULT 'saved',
 applied BIGINT,
 updated BIGINT NOT NULL,
 notes TEXT DEFAULT ''
);
CREATE INDEX applications_by_student ON applications(student);

CREATE TABLE interview_sessions (
 id VARCHAR(36) PRIMARY KEY,
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 role TEXT NOT NULL,
 scheduled TEXT,
 interviewer TEXT,
 status VARCHAR(20) NOT NULL DEFAULT 'planned',
 rating INTEGER,
 notes TEXT,
 created BIGINT NOT NULL
);
CREATE INDEX interview_sessions_by_student ON interview_sessions(student);
