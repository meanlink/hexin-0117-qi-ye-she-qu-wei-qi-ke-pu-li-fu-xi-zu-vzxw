CREATE TABLE plans (
    group_key TEXT PRIMARY KEY,
    learner TEXT NOT NULL REFERENCES roster(learner),
    day INTEGER NOT NULL,
    minutes INTEGER NOT NULL,
    board_size INTEGER NOT NULL,
    learner_revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'issued' CHECK(state IN ('issued','review')),
    UNIQUE(learner,day)
);
CREATE TABLE sets (
    group_key TEXT NOT NULL REFERENCES plans(group_key),
    card TEXT NOT NULL REFERENCES cards(card),
    position INTEGER NOT NULL,
    card_revision INTEGER NOT NULL,
    skill_version INTEGER NOT NULL,
    PRIMARY KEY(group_key,card),
    UNIQUE(group_key,position)
);
