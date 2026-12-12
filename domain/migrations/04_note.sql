CREATE TABLE proofs (
    note TEXT PRIMARY KEY,
    learner TEXT NOT NULL REFERENCES roster(learner),
    skill TEXT NOT NULL REFERENCES skills(skill),
    day INTEGER NOT NULL,
    points INTEGER NOT NULL CHECK(points BETWEEN 0 AND 100),
    source TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'valid' CHECK(status IN ('valid','invalidated')),
    UNIQUE(learner,skill,day,source)
);
