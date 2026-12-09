CREATE TABLE students (
 id VARCHAR(36) PRIMARY KEY, email VARCHAR(254) UNIQUE NOT NULL,
 password TEXT NOT NULL, profile TEXT NOT NULL
);
CREATE TABLE sessions (
 token VARCHAR(64) PRIMARY KEY, student VARCHAR(36) NOT NULL REFERENCES students(id), expires BIGINT NOT NULL
);
CREATE TABLE analyses (
 id VARCHAR(36) PRIMARY KEY, student VARCHAR(36) NOT NULL REFERENCES students(id),
 title TEXT NOT NULL, snapshot TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX analyses_by_student ON analyses(student);