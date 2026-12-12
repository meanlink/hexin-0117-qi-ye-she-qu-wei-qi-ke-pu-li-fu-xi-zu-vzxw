"""围棋先修图。"""
from domain.inputs import fail, integer, one, rows, text


def teach_skill(conn, body, role):
    skill = text(body, 'skill')
    branch = text(body, 'branch')
    grade = integer(body, 'grade', 1,9)
    caption = text(body, 'caption')


    row_id = conn.execute(
        'INSERT INTO skills (skill, branch, grade, caption) VALUES (?, ?, ?, ?)',
        (skill, branch, grade, caption,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT skill, branch, grade, caption FROM skills WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def skill_record(conn, body, role):
    skill = text(body, 'skill')
    item = one(
        conn,
        'SELECT * FROM skills WHERE skill=?',
        (skill,),
        'Unknown skills reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def branch_outline(conn, body, role):
    branch = text(body, 'branch')

    data = rows(
        conn,
        'SELECT skill,grade,caption FROM skills WHERE branch=? ORDER BY grade,skill  LIMIT 100',
        (branch,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def first_grades(conn, body, role):
    grade = integer(body, 'grade', 1,9)

    data = rows(
        conn,
        'SELECT skill,grade,branch FROM skills WHERE grade<=? ORDER BY grade,skill  LIMIT 100',
        (grade,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def held_skills(conn, body, role):

    data = rows(
        conn,
        "SELECT skill,edition FROM skills WHERE state='held' ORDER BY skill  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def graded_branches(conn, body, role):
    grade = integer(body, 'grade', 1,9)

    data = rows(
        conn,
        'SELECT branch,count(*) skills FROM skills WHERE grade>=? GROUP BY branch ORDER BY branch  LIMIT 100',
        (grade,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def direct_children(conn, body, role):
    parent = text(body, 'parent')

    data = rows(
        conn,
        'SELECT child,parent FROM prerequisites WHERE parent=? ORDER BY child  LIMIT 100',
        (parent,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def mastery_cuts(conn, body, role):
    branch = text(body, 'branch')
    lo = integer(body, 'lo', 1,9)
    hi = integer(body, 'hi', 1,9)

    data = rows(
        conn,
        'SELECT skill,caption,grade FROM skills WHERE branch=? AND grade BETWEEN ? AND ? ORDER BY grade  LIMIT 100',
        (branch, lo, hi,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def hold_skill(conn, body, role):
    skill = text(body, 'skill')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM skills WHERE skill=?',
        (skill,),
    )
    if previous['state'] != 'active':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['edition'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE skills SET state=?, edition=edition+1 WHERE skill=?',
        ('held', skill),
    )

    return dict(one(
        conn,
        'SELECT skill, state, edition FROM skills WHERE skill=?',
        (skill,),
    ))



def attach_prerequisite(conn, body, role):
    child = text(body, 'child')
    parent = text(body, 'parent')
    if child==parent or child in ancestry(conn,parent):
        fail('Prerequisites cannot loop to the same lesson',code='cycle')
    required=one(conn,'SELECT grade FROM skills WHERE skill=?',(parent,))
    lesson=one(conn,'SELECT grade FROM skills WHERE skill=?',(child,))
    if required['grade']>lesson['grade']:
        fail('Add prerequisites at or below the new lesson band',code='requires_advanced')

    row_id = conn.execute(
        'INSERT INTO prerequisites (child, parent) VALUES (?, ?)',
        (child, parent,),
    ).lastrowid
    conn.execute('UPDATE skills SET edition=edition+1 WHERE skill=?',(child,))
    recorded = one(
        conn,
        'SELECT child, parent FROM prerequisites WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}




def ancestry(conn,skill):
    results=rows(conn,"""
        WITH RECURSIVE upstream(required) AS (
            SELECT parent FROM prerequisites WHERE child=?
            UNION SELECT p.parent FROM prerequisites p JOIN upstream u ON u.required=p.child
        ) SELECT required FROM upstream ORDER BY required
    """,(skill,))
    return {x['required'] for x in results}
