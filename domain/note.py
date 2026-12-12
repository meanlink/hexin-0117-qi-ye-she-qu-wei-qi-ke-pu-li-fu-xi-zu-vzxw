"""课后证据时序。"""
from domain.inputs import fail, integer, one, rows, text


def log_lesson(conn, body, role):
    note = text(body, 'note')
    learner = text(body, 'learner')
    skill = text(body, 'skill')
    day = integer(body, 'day')
    points = integer(body, 'points', 0,100)
    source = text(body, 'source')


    row_id = conn.execute(
        'INSERT INTO proofs (note, learner, skill, day, points, source) VALUES (?, ?, ?, ?, ?, ?)',
        (note, learner, skill, day, points, source,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT note, learner, skill, day, points, source FROM proofs WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def note_record(conn, body, role):
    note = text(body, 'note')
    item = one(
        conn,
        'SELECT * FROM proofs WHERE note=?',
        (note,),
        'Unknown proofs reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def student_proofs(conn, body, role):
    learner = text(body, 'learner')

    data = rows(
        conn,
        'SELECT note,skill,day,points FROM proofs WHERE learner=? ORDER BY day,note  LIMIT 100',
        (learner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def proof_owners(conn, body, role):
    skill = text(body, 'skill')

    data = rows(
        conn,
        'SELECT source,count(DISTINCT learner) students FROM proofs WHERE skill=? GROUP BY source ORDER BY source  LIMIT 100',
        (skill,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def approved_proofs(conn, body, role):
    learner = text(body, 'learner')
    min = integer(body, 'min', 0,100)

    data = rows(
        conn,
        "SELECT note,day,points FROM proofs WHERE learner=? AND points>=? AND status='valid' ORDER BY day  LIMIT 100",
        (learner, min,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def withdrawn_proofs(conn, body, role):
    learner = text(body, 'learner')

    data = rows(
        conn,
        "SELECT note,revision FROM proofs WHERE learner=? AND status='invalidated' ORDER BY note  LIMIT 100",
        (learner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def evidence_age(conn, body, role):
    learner = text(body, 'learner')
    day = integer(body, 'day')

    data = rows(
        conn,
        'SELECT note,day,skill FROM proofs WHERE learner=? AND day<=? ORDER BY day DESC,note  LIMIT 100',
        (learner, day,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def invalidate_proof(conn, body, role):
    note = text(body, 'note')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM proofs WHERE note=?',
        (note,),
    )
    if previous['status'] != 'valid':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE proofs SET status=?, revision=revision+1 WHERE note=?',
        ('invalidated', note),
    )

    return dict(one(
        conn,
        'SELECT note, status, revision FROM proofs WHERE note=?',
        (note,),
    ))




def learnt(conn,learner,day):
    evidence=rows(conn,"""
        SELECT p.skill,p.note,p.points,p.revision FROM proofs p JOIN skills s USING(skill)
        WHERE p.learner=? AND p.day BETWEEN ? AND ? AND p.points>=70 AND p.status='valid' AND s.state='active'
        ORDER BY p.day DESC,p.points DESC,p.note
    """,(learner,day-60,day))
    active={}
    for result in evidence:
        active.setdefault(result['skill'],(result['note'],result['revision']))
    return active



def evidence_for_day(conn,body,role):
    return {'proofs':len(learnt(conn,text(body,'learner'),integer(body,'day')))}
