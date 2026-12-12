-- 串讲课排课：谱库、课目（带先修图）、课表与讲谱进度。

CREATE TABLE lesson_topics (
    topic TEXT PRIMARY KEY,
    branch TEXT NOT NULL,
    grade INTEGER NOT NULL CHECK(grade BETWEEN 1 AND 9),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'active' CHECK(state IN ('active','held'))
);

CREATE TABLE topic_prerequisites (
    topic TEXT NOT NULL REFERENCES lesson_topics(topic),
    requires TEXT NOT NULL REFERENCES lesson_topics(topic),
    PRIMARY KEY(topic, requires),
    CHECK(topic != requires)
);

CREATE TABLE library_scores (
    score TEXT PRIMARY KEY,
    topic TEXT NOT NULL REFERENCES lesson_topics(topic),
    board_size INTEGER NOT NULL CHECK(board_size IN (9,13,19)),
    minutes INTEGER NOT NULL CHECK(minutes > 0),
    revision INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'ready' CHECK(state IN ('ready','withdrawn'))
);
CREATE INDEX idx_scores_lookup ON library_scores(board_size, state, topic);

CREATE TABLE lessons (
    lesson_no TEXT PRIMARY KEY,
    board_size INTEGER NOT NULL CHECK(board_size IN (9,13,19)),
    total_minutes INTEGER NOT NULL CHECK(total_minutes > 0),
    scheduled_minutes INTEGER NOT NULL DEFAULT 0,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','short','completed')),
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE lesson_items (
    lesson_no TEXT NOT NULL REFERENCES lessons(lesson_no),
    position INTEGER NOT NULL CHECK(position > 0),
    topic TEXT NOT NULL,
    score TEXT NOT NULL,
    minutes INTEGER NOT NULL CHECK(minutes > 0),
    state TEXT NOT NULL DEFAULT 'scheduled' CHECK(state IN ('scheduled','delivered')),
    delivered_at TEXT,
    PRIMARY KEY(lesson_no, position),
    UNIQUE(lesson_no, score)
);
CREATE INDEX idx_items_topic ON lesson_items(lesson_no, topic);
