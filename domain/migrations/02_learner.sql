CREATE TABLE roster (
    learner TEXT PRIMARY KEY,
    club TEXT NOT NULL,
    band INTEGER NOT NULL CHECK(band BETWEEN 1 AND 9),
    weekly INTEGER NOT NULL CHECK(weekly>0),
    interest TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'practicing' CHECK(state IN ('practicing','rest'))
);
