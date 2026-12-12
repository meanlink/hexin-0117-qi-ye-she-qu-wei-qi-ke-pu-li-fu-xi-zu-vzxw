CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE skills (
    skill TEXT PRIMARY KEY,
    branch TEXT NOT NULL,
    grade INTEGER NOT NULL CHECK(grade BETWEEN 1 AND 9),
    caption TEXT NOT NULL,
    edition INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','held')),
    UNIQUE(branch,caption)
);
CREATE TABLE prerequisites (
    child TEXT NOT NULL REFERENCES skills(skill),
    parent TEXT NOT NULL REFERENCES skills(skill),
    PRIMARY KEY(child,parent),
    CHECK(child!=parent)
);
