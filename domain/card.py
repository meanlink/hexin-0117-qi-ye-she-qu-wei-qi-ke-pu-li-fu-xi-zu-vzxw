"""原题谱例。"""
from domain.inputs import fail, integer, one, rows, text


def record_card(conn, body, role):
    card = text(body, 'card')
    skill = text(body, 'skill')
    board_size = integer(body, 'board_size', 9,19)
    minutes = integer(body, 'minutes', 1,60)
    owner = text(body, 'owner')
    theme = text(body, 'theme')
    if board_size not in (9,13,19):
        fail('Choose a supported Go board',400,'unsupported_board')

    row_id = conn.execute(
        'INSERT INTO cards (card, skill, board_size, minutes, owner, theme) VALUES (?, ?, ?, ?, ?, ?)',
        (card, skill, board_size, minutes, owner, theme,),
    ).lastrowid

    recorded = one(
        conn,
        'SELECT card, skill, board_size, minutes, owner, theme FROM cards WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def card_record(conn, body, role):
    card = text(body, 'card')
    item = one(
        conn,
        'SELECT * FROM cards WHERE card=?',
        (card,),
        'Unknown cards reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def board_examples(conn, body, role):
    board_size = integer(body, 'board_size', 9,19)

    data = rows(
        conn,
        'SELECT card,skill,minutes FROM cards WHERE board_size=? ORDER BY minutes,card  LIMIT 100',
        (board_size,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def coach_examples(conn, body, role):
    owner = text(body, 'owner')

    data = rows(
        conn,
        'SELECT card,skill,state FROM cards WHERE owner=? ORDER BY skill,card  LIMIT 100',
        (owner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def theme_examples(conn, body, role):
    theme = text(body, 'theme')

    data = rows(
        conn,
        "SELECT card,board_size,minutes FROM cards WHERE theme=? AND state='ready' ORDER BY minutes,card  LIMIT 100",
        (theme,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def removed_examples(conn, body, role):
    owner = text(body, 'owner')

    data = rows(
        conn,
        "SELECT card,skill,revision FROM cards WHERE owner=? AND state='removed' ORDER BY card  LIMIT 100",
        (owner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def short_examples(conn, body, role):
    time = integer(body, 'time', 1,60)

    data = rows(
        conn,
        'SELECT card,board_size,skill FROM cards WHERE minutes<=? ORDER BY minutes,card  LIMIT 100',
        (time,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def challenges_by_grade(conn, body, role):
    board_size = integer(body, 'board_size', 9,19)

    data = rows(
        conn,
        'SELECT s.grade,count(*) examples FROM cards c JOIN skills s USING(skill) WHERE c.board_size=? GROUP BY grade ORDER BY grade  LIMIT 100',
        (board_size,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def retire_example(conn, body, role):
    card = text(body, 'card')
    expected_revision = integer(body, 'revision', 1)
    previous = one(
        conn,
        'SELECT * FROM cards WHERE card=?',
        (card,),
    )
    if previous['state'] != 'ready':
        fail('Current business state does not support this change', code='wrong_state')
    if previous['revision'] != expected_revision:
        fail('A newer business revision is already present', code='stale_revision')

    conn.execute(
        'UPDATE cards SET state=?, revision=revision+1 WHERE card=?',
        ('removed', card),
    )

    return dict(one(
        conn,
        'SELECT card, state, revision FROM cards WHERE card=?',
        (card,),
    ))
