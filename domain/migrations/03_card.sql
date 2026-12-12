CREATE TABLE cards (
    card TEXT PRIMARY KEY,
    skill TEXT NOT NULL REFERENCES skills(skill),
    board_size INTEGER NOT NULL CHECK(board_size IN (9,13,19)),
    minutes INTEGER NOT NULL CHECK(minutes>0),
    owner TEXT NOT NULL,
    theme TEXT NOT NULL,
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','removed')),
    UNIQUE(owner,card)
);
