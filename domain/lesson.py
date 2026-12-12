"""串讲课：谱库、课目先修图与限时排课、讲谱登记和中断恢复。"""
from domain.inputs import fail, integer, one, rows, text

MAX_ITEMS = 5
BOARDS = (9, 13, 19)


def _board(body):
    board_size = integer(body, 'board_size', 9, 19)
    if board_size not in BOARDS:
        fail('Choose a supported Go board', 400, 'unsupported_board')
    return board_size


def _topic_list(body):
    raw = body.get('topics')
    if not isinstance(raw, list) or not 1 <= len(raw) <= 20:
        fail('topics requires a list of one to twenty topic keys', 400, 'invalid_input')
    values = [text({'value': item}, 'value') for item in raw]
    ordered = []
    for value in values:
        if value not in ordered:
            ordered.append(value)
    return ordered


# ---------------------------------------------------------------- 课目与先修

def register_lesson_topic(conn, body, role):
    topic = text(body, 'topic')
    branch = text(body, 'branch')
    grade = integer(body, 'grade', 1, 9)

    row_id = conn.execute(
        'INSERT INTO lesson_topics (topic, branch, grade) VALUES (?, ?, ?)',
        (topic, branch, grade),
    ).lastrowid
    recorded = one(
        conn,
        'SELECT topic, branch, grade, state, revision FROM lesson_topics WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}


def hold_lesson_topic(conn, body, role):
    topic = text(body, 'topic')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM lesson_topics WHERE topic=?',
        (topic,),
        'Unknown topics reference',
    )
    if previous['state'] != 'active':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        "UPDATE lesson_topics SET state='held', revision=revision+1 WHERE topic=?",
        (topic,),
    )
    return dict(one(
        conn,
        'SELECT topic, state, revision FROM lesson_topics WHERE topic=?',
        (topic,),
    ))


def attach_topic_prerequisite(conn, body, role):
    topic = text(body, 'topic')
    requires = text(body, 'requires')
    one(conn, 'SELECT topic FROM lesson_topics WHERE topic=?', (topic,), 'Unknown topics reference')
    one(conn, 'SELECT topic FROM lesson_topics WHERE topic=?', (requires,), 'Unknown topics reference')
    if topic == requires or topic in topic_closure(conn, requires):
        fail('Prerequisites cannot loop to the same lesson', code='cycle')

    row_id = conn.execute(
        'INSERT INTO topic_prerequisites (topic, requires) VALUES (?, ?)',
        (topic, requires),
    ).lastrowid
    recorded = one(
        conn,
        'SELECT topic, requires FROM topic_prerequisites WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}


def topic_closure(conn, topic):
    data = rows(conn, """
        WITH RECURSIVE upstream(required) AS (
            SELECT requires FROM topic_prerequisites WHERE topic=?
            UNION
            SELECT p.requires FROM topic_prerequisites p
            JOIN upstream u ON p.topic=u.required
        ) SELECT required FROM upstream
    """, (topic,))
    return {item['required'] for item in data}


def topic_descendants(conn, topic):
    """所有以该课目为（传递）先修的下游课目。"""
    data = rows(conn, """
        WITH RECURSIVE downstream(child) AS (
            SELECT topic FROM topic_prerequisites WHERE requires=?
            UNION
            SELECT p.topic FROM topic_prerequisites p
            JOIN downstream d ON p.requires=d.child
        ) SELECT child FROM downstream
    """, (topic,))
    return {item['child'] for item in data}


def topic_record(conn, body, role):
    topic = text(body, 'topic')
    item = one(
        conn,
        'SELECT * FROM lesson_topics WHERE topic=?',
        (topic,),
        'Unknown topics reference',
    )
    return {**dict(item), 'found': True,
            'requires': sorted(topic_closure(conn, topic))}


# ---------------------------------------------------------------------- 谱库

def register_library_score(conn, body, role):
    score = text(body, 'score')
    topic = text(body, 'topic')
    board_size = _board(body)
    minutes = integer(body, 'minutes', 1, 120)
    one(conn, 'SELECT topic FROM lesson_topics WHERE topic=?', (topic,), 'Unknown topics reference')

    row_id = conn.execute(
        'INSERT INTO library_scores (score, topic, board_size, minutes) VALUES (?, ?, ?, ?)',
        (score, topic, board_size, minutes),
    ).lastrowid
    recorded = one(
        conn,
        'SELECT score, topic, board_size, minutes, state, revision FROM library_scores WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}


def withdraw_library_score(conn, body, role):
    score = text(body, 'score')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM library_scores WHERE score=?',
        (score,),
        'Unknown library_scores reference',
    )
    if previous['state'] != 'ready':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        "UPDATE library_scores SET state='withdrawn', revision=revision+1 WHERE score=?",
        (score,),
    )
    return dict(one(
        conn,
        'SELECT score, state, revision FROM library_scores WHERE score=?',
        (score,),
    ))


def level_score_counts(conn, body, role):
    """各级仍在用的谱数：撤掉的谱、停用课目的谱都不计。"""
    board_size = _board(body)
    data = rows(conn, """
        SELECT t.grade AS grade, count(*) AS scores
        FROM library_scores s
        JOIN lesson_topics t ON t.topic = s.topic
        WHERE s.board_size=? AND s.state='ready' AND t.state='active'
        GROUP BY t.grade
        ORDER BY t.grade
    """, (board_size,))
    return {'board_size': board_size, 'records': data, 'count': len(data)}


def withdrawn_library_scores(conn, body, role):
    board_size = _board(body)
    total = one(conn, """
        SELECT count(*) AS n FROM library_scores
        WHERE board_size=? AND state='withdrawn'
    """, (board_size,))['n']
    return {'board_size': board_size, 'withdrawn': total}


def topic_library(conn, body, role):
    topic = text(body, 'topic')
    one(conn, 'SELECT topic FROM lesson_topics WHERE topic=?', (topic,), 'Unknown topics reference')
    data = rows(conn, """
        SELECT score, board_size, minutes, revision
        FROM library_scores
        WHERE topic=? AND state='ready'
        ORDER BY minutes, score
        LIMIT 100
    """, (topic,))
    return {'records': data, 'count': len(data), 'truncated': len(data) == 100}


# ---------------------------------------------------------------------- 排课

def _ready_score(conn, board_size, topic):
    return conn.execute(
        "SELECT score, minutes FROM library_scores "
        "WHERE board_size=? AND topic=? AND state='ready' "
        "ORDER BY minutes, score LIMIT 1",
        (board_size, topic),
    ).fetchone()


def _prereq_order(conn, wanted):
    """先修闭包上的 Kahn 拓扑，确定且可复现。
    出列键为（是否目标课目、级别、分支、课目）：被教练点名的课目优先于
    自动拉入的先修，于是死活链逐级走到所请求的三级；随后同级的手筋、收官
    两个分支依次铺开。先修必在相应课目之前，共用基础课只出现一次。"""
    wanted_set = set(wanted)
    closure = set(wanted_set)
    for topic in wanted_set:
        for row in conn.execute("""
            WITH RECURSIVE upstream(required) AS (
                SELECT requires FROM topic_prerequisites WHERE topic=?
                UNION
                SELECT p.requires FROM topic_prerequisites p
                JOIN upstream u ON p.topic=u.required
            ) SELECT required FROM upstream
        """, (topic,)):
            closure.add(row['required'])

    prereqs = {}
    dependents = {}
    for topic in closure:
        blocked_by = {
            row['requires']
            for row in conn.execute(
                'SELECT requires FROM topic_prerequisites WHERE topic=?', (topic,))
        } & closure
        prereqs[topic] = blocked_by
        for required in blocked_by:
            dependents.setdefault(required, set()).add(topic)

    keys = tuple(closure)
    placeholders = ','.join('?' for _ in keys)
    meta = {
        row['topic']: (row['grade'], row['branch'])
        for row in conn.execute(
            f"SELECT topic, branch, grade FROM lesson_topics WHERE topic IN ({placeholders})",
            keys)
    }

    def rank(topic):
        grade, topic_branch = meta[topic]
        # 先修基础课（0）先于教练点名的目标课（1），目标课内再按级别、分支。
        return (topic in wanted_set, grade, topic_branch, topic)

    available = [topic for topic in closure if not prereqs[topic]]
    ordered = []
    while available:
        available.sort(key=rank)
        topic = available.pop(0)
        ordered.append(topic)
        for child in sorted(dependents.get(topic, ())):
            prereqs[child].discard(topic)
            if not prereqs[child]:
                available.append(child)
    return ordered


def open_lesson(conn, body, role):
    lesson_no = text(body, 'lesson_no')
    board_size = _board(body)
    total_minutes = integer(body, 'total_minutes', 1, 600)
    wanted = _topic_list(body)
    for topic in wanted:
        one(conn, 'SELECT topic FROM lesson_topics WHERE topic=?', (topic,),
            'Unknown topics reference')
    # 同课号的并发开课申请共享同一份已落库排课，顺序天然一致。
    existing = conn.execute('SELECT lesson_no FROM lessons WHERE lesson_no=?',
                            (lesson_no,)).fetchone()
    if existing:
        return lesson_view(conn, lesson_no)

    picked = []
    blocked = set()          # 先修课目排不进去，下游课目沿先修边连锁不可排
    remaining = total_minutes
    for topic in _prereq_order(conn, wanted):
        if len(picked) >= MAX_ITEMS:
            break
        if topic in blocked:
            continue
        topic_row = one(conn, 'SELECT state FROM lesson_topics WHERE topic=?', (topic,))
        if topic_row['state'] != 'active':
            blocked.add(topic)
            blocked |= topic_descendants(conn, topic)  # 下游连锁不可排
            continue
        score = _ready_score(conn, board_size, topic)
        if score is None or score['minutes'] > remaining:
            blocked.add(topic)
            blocked |= topic_descendants(conn, topic)
            continue
        remaining -= score['minutes']
        picked.append((topic, score))

    if not picked:
        fail('No topic can fit into this lesson', code='lesson_short')

    conn.execute(
        'INSERT INTO lessons (lesson_no, board_size, total_minutes, scheduled_minutes, state) '
        'VALUES (?, ?, ?, ?, ?)',
        (lesson_no, board_size, total_minutes, total_minutes - remaining, 'open'),
    )
    for position, (topic, score) in enumerate(picked, 1):
        conn.execute(
            'INSERT INTO lesson_items (lesson_no, position, topic, score, minutes) '
            'VALUES (?, ?, ?, ?, ?)',
            (lesson_no, position, topic, score['score'], score['minutes']),
        )
    return lesson_view(conn, lesson_no)


def lesson_view(conn, lesson_no):
    lesson = one(conn, 'SELECT * FROM lessons WHERE lesson_no=?', (lesson_no,),
                 'Unknown lessons reference')
    items = rows(conn, """
        SELECT position, topic, score, minutes, state
        FROM lesson_items WHERE lesson_no=? ORDER BY position
    """, (lesson_no,))
    used = sum(item['minutes'] for item in items if item['state'] == 'delivered')
    return {
        'lesson_no': lesson['lesson_no'],
        'board_size': lesson['board_size'],
        'total_minutes': lesson['total_minutes'],
        'scheduled_minutes': lesson['scheduled_minutes'],
        'state': lesson['state'],
        'used_minutes': used,
        'remaining_minutes': lesson['total_minutes'] - used,
        'unscheduled_minutes': lesson['total_minutes'] - lesson['scheduled_minutes'],
        'items': items,
    }


def lesson_record(conn, body, role):
    return lesson_view(conn, text(body, 'lesson_no'))


def deliver_library_score(conn, body, role):
    """每讲完一张登记一次；约束是先修谱必先登记，而非死板的位置顺序。"""
    lesson_no = text(body, 'lesson_no')
    score = text(body, 'score')
    one(conn, 'SELECT lesson_no FROM lessons WHERE lesson_no=?', (lesson_no,),
        'Unknown lessons reference')
    item = one(conn, """
        SELECT * FROM lesson_items WHERE lesson_no=? AND score=?
    """, (lesson_no, score), 'Score is not scheduled in this lesson')
    if item['state'] == 'delivered':
        fail('This score has already been registered', code='already_delivered')
    # 先修课目先讲；已被停用而移出余单的先修不再卡住登记，因此恢复后顺序不限。
    for row in conn.execute(
        'SELECT requires FROM topic_prerequisites WHERE topic=?', (item['topic'],)):
        prereq = conn.execute(
            'SELECT state FROM lesson_items WHERE lesson_no=? AND topic=?',
            (lesson_no, row['requires']),
        ).fetchone()
        if prereq is not None and prereq['state'] != 'delivered':
            fail('Prerequisite scores must be registered first', code='prereq_first')

    conn.execute("""
        UPDATE lesson_items
        SET state='delivered', delivered_at=CURRENT_TIMESTAMP
        WHERE lesson_no=? AND position=?
    """, (lesson_no, item['position']))
    pending = conn.execute(
        "SELECT count(*) AS n FROM lesson_items WHERE lesson_no=? AND state='scheduled'",
        (lesson_no,),
    ).fetchone()['n']
    if pending == 0:
        conn.execute("UPDATE lessons SET state='completed' WHERE lesson_no=?", (lesson_no,))
    return lesson_view(conn, lesson_no)


def bulk_withdrawn_scores(conn, board_size, topic, count, prefix):
    """批量载入历史撤谱（供演示与大容量压测建库，不走命令边界）。"""
    conn.executemany(
        "INSERT INTO library_scores (score, topic, board_size, minutes, state) "
        "VALUES (?, ?, ?, 4, 'withdrawn')",
        ((f'{prefix}-{index:05d}', topic, board_size) for index in range(count)),
    )
    return {'topic': topic, 'withdrawn_inserted': count}


def lesson_resume(conn, body, role):
    """中断恢复：已讲谱与已用时可回查，停用课目的未讲谱从余单剔除。"""
    lesson_no = text(body, 'lesson_no')
    view = lesson_view(conn, lesson_no)
    remaining_items = []
    dropped = []
    for item in view['items']:
        if item['state'] == 'delivered':
            continue
        topic_state = one(conn, 'SELECT state FROM lesson_topics WHERE topic=?',
                          (item['topic'],))['state']
        if topic_state == 'active':
            remaining_items.append({
                'position': item['position'],
                'topic': item['topic'],
                'score': item['score'],
                'minutes': item['minutes'],
            })
        else:
            dropped.append(item['topic'])
    view['remaining_items'] = remaining_items
    view['dropped_topics'] = dropped
    return view
