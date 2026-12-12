CREATE TABLE interview_focus (
 student VARCHAR(36) NOT NULL REFERENCES students(id),
 role VARCHAR(80) NOT NULL,
 skill VARCHAR(120) NOT NULL,
 PRIMARY KEY (student, role, skill)
);
