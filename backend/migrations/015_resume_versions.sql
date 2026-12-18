CREATE TABLE IF NOT EXISTS resume_versions (
    id TEXT PRIMARY KEY,
    student TEXT NOT NULL,
    name TEXT NOT NULL,
    profile TEXT NOT NULL,
    created INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_resume_versions_student ON resume_versions(student, created DESC);
