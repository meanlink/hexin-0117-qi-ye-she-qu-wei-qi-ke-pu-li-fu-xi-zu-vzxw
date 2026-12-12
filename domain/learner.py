"""学员节奏。"""
from domain.inputs import fail, integer, one, rows, text


def enrol_learner(conn, body, role):
    learner = text(body, 'learner')
    club = text(body, 'club')
    band = integer(body, 'band', 1,9)
    weekly = integer(body, 'weekly', 1,20)
    interest = text(body, 'interest')


    row_id = conn.execute(
        'INSERT INTO roster (learner, club, band, weekly, interest) VALUES (?, ?, ?, ?, ?)',
        (learner, club, band, weekly, interest,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT learner, club, band, weekly, interest FROM roster WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def learner_record(conn, body, role):
    learner = text(body, 'learner')
    item = one(
        conn,
        'SELECT * FROM roster WHERE learner=?',
        (learner,),
        'Unknown roster reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def club_roster(conn, body, role):
    club = text(body, 'club')

    data = rows(
        conn,
        'SELECT learner,band,interest FROM roster WHERE club=? ORDER BY band,learner  LIMIT 100',
        (club,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def learner_interests(conn, body, role):
    club = text(body, 'club')

    data = rows(
        conn,
        'SELECT interest,count(*) interest_count FROM roster WHERE club=? GROUP BY interest  LIMIT 100',
        (club,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def band_waitlist(conn, body, role):
    club = text(body, 'club')
    band = integer(body, 'band', 1,9)

    data = rows(
        conn,
        'SELECT learner,interest FROM roster WHERE club=? AND band>=? ORDER BY band,learner  LIMIT 100',
        (club, band,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def weekly_capacity(conn, body, role):
    club = text(body, 'club')

    data = rows(
        conn,
        'SELECT club,sum(weekly) letters FROM roster WHERE club=? GROUP BY club  LIMIT 100',
        (club,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def resting_members(conn, body, role):
    club = text(body, 'club')

    data = rows(
        conn,
        "SELECT learner,band,revision FROM roster WHERE club=? AND state='rest' ORDER BY learner  LIMIT 100",
        (club,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def shortcut_targets(conn, body, role):
    interest = text(body, 'interest')
    cap = integer(body, 'cap', 1,20)

    data = rows(
        conn,
        'SELECT learner,band,weekly FROM roster WHERE interest=? AND weekly<=? ORDER BY weekly,learner  LIMIT 100',
        (interest, cap,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def pause_lessons(conn, body, role):
    learner = text(body, 'learner')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM roster WHERE learner=?',
        (learner,),
    )
    if previous['state'] != 'practicing':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE roster SET state=?, revision=revision+1 WHERE learner=?',
        ('rest', learner),
    )

    return dict(one(
        conn,
        'SELECT learner, state, revision FROM roster WHERE learner=?',
        (learner,),
    ))




def update_preferences(conn,body,role):
    learner=learner_record(conn,body,role)
    interest=text(body,'interest')
    envelope=integer(body,'weekly',1,20)
    if learner['revision']!=integer(body,'revision',1):
        fail('The learner updated their plan',code='preference_changed')
    conn.execute('UPDATE roster SET interest=?,weekly=?,revision=revision+1 WHERE learner=?',(interest,envelope,learner['learner']))
    return learner_record(conn,body,role)
