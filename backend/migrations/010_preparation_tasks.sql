CREATE TABLE preparation_tasks (
 analysis VARCHAR(36) NOT NULL REFERENCES analyses(id),
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 revision INTEGER NOT NULL,
 skill VARCHAR(256) NOT NULL,
 status VARCHAR(32) NOT NULL,
 PRIMARY KEY (analysis, student, revision, skill)
);

CREATE TABLE preparation_preferences (
 analysis VARCHAR(36) NOT NULL REFERENCES analyses(id),
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 revision INTEGER NOT NULL,
 preferences TEXT NOT NULL,
 PRIMARY KEY (analysis, student, revision)
);
