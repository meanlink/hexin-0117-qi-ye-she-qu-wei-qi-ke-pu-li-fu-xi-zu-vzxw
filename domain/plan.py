"""复习卡组与频控。"""
from domain.inputs import fail, integer, one, rows, text


def issue_cards(conn, body, role):
    group_key = text(body, 'group_key')
    learner = text(body, 'learner')
    day = integer(body, 'day')
    minutes = integer(body, 'minutes', 1,90)
    board_size = integer(body, 'board_size', 9,19)
    proposal=suggest_review(conn,body,role)
    if not proposal['cards']:
        fail('No releasable cards at this event time',code='no_safe_cards')

    row_id = conn.execute(
        'INSERT INTO plans (group_key, learner, day, minutes, board_size) VALUES (?, ?, ?, ?, ?)',
        (group_key, learner, day, minutes, board_size,),
    ).lastrowid
    conn.execute('UPDATE plans SET learner_revision=? WHERE group_key=?',(proposal['revision'],group_key))
    for pos,member in enumerate(proposal['cards'],1):
        conn.execute('INSERT INTO sets VALUES (?,?,?,?,?)',(group_key,member['card'],pos,member['card_revision'],member['edition']))
    recorded = one(
        conn,
        'SELECT group_key, learner, day, minutes, board_size FROM plans WHERE rowid=?',
        (row_id,),
    )
    return {**dict(recorded), 'row_id': row_id}



def plan_record(conn, body, role):
    group_key = text(body, 'group_key')
    item = one(
        conn,
        'SELECT * FROM plans WHERE group_key=?',
        (group_key,),
        'Unknown plans reference',
    )

    return {
        **dict(item),
        'found': True,
    }



def student_sets(conn, body, role):
    learner = text(body, 'learner')

    data = rows(
        conn,
        'SELECT group_key,day,state FROM plans WHERE learner=? ORDER BY day,group_key  LIMIT 100',
        (learner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def delivered_members(conn, body, role):
    group_key = text(body, 'group_key')

    data = rows(
        conn,
        'SELECT card,position,card_revision FROM sets WHERE group_key=? ORDER BY position  LIMIT 100',
        (group_key,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def skill_exposure(conn, body, role):

    data = rows(
        conn,
        'SELECT card,count(*) allocations FROM sets GROUP BY card ORDER BY card  LIMIT 100',
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def held_sets(conn, body, role):

    data = rows(
        conn,
        "SELECT group_key,learner,day FROM plans WHERE state='review' ORDER BY day,group_key  LIMIT 100",
        (),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



def school_load(conn, body, role):
    learner = text(body, 'learner')

    data = rows(
        conn,
        'SELECT day,count(*) groups FROM plans WHERE learner=? GROUP BY day ORDER BY day  LIMIT 100',
        (learner,),
    )
    return {
        'records': data,
        'count': len(data),
        'truncated': len(data) == 100,
    }



from domain.skill import ancestry
from domain.note import learnt


def suggest_review(conn,body,role):
    learner=text(body,'learner')
    day=integer(body,'day'); board=integer(body,'board_size',9,19); budget=integer(body,'minutes',1,90)
    profile=one(conn,'SELECT * FROM roster WHERE learner=?',(learner,))
    recent=rows(conn,"SELECT p.group_key,s.card FROM plans p JOIN sets s USING(group_key) WHERE p.learner=? AND p.day BETWEEN ? AND ?",(learner,day-6,day))
    if len({item['group_key'] for item in recent})>=profile['weekly'] or profile['state']!='practicing':
        return {'cards':[],'reason':'cooldown','revision':profile['revision']}
    seen={item['card'] for item in recent}
    mastery=learnt(conn,learner,day)
    possible=rows(conn,"SELECT c.*,s.grade,s.branch,s.edition FROM cards c JOIN skills s USING(skill) WHERE c.board_size=? AND s.grade<=? AND c.state='ready' AND s.state='active' ORDER BY c.card",(board,profile['band']))
    possible.sort(key=lambda x:(x['branch']!=profile['interest'],x['skill'] in mastery,x['minutes'],x['card']))
    chosen=[]
    for item in possible:
        required=ancestry(conn,item['skill'])
        if item['card'] in seen or budget<item['minutes'] or required-mastery.keys():
            continue
        budget-=item['minutes']
        chosen.append(dict(card=item['card'],card_revision=item['revision'],skill=item['skill'],edition=item['edition']))
    return {'cards':chosen,'reason':'matches' if chosen else 'needs_prereq','revision':profile['revision']}


def expire_sets(conn):
    for row in rows(conn,"SELECT p.*,r.revision AS current_revision FROM plans p JOIN roster r USING(learner) WHERE p.state='issued' ORDER BY p.group_key"):
        mastery=learnt(conn,row['learner'],row['day'])
        members=rows(conn,'SELECT a.card,a.card_revision,a.skill_version,c.revision AS current,s.edition,s.skill,c.state, s.state AS skill_state FROM sets a JOIN cards c USING(card) JOIN skills s USING(skill) WHERE a.group_key=?',(row['group_key'],))
        if row['current_revision']!=row['learner_revision'] or any(
            c['card_revision']!=c['current'] or c['skill_version']!=c['edition'] or c['state']!='ready' or c['skill_state']!='active'
            or ancestry(conn,c['skill'])-mastery.keys() for c in members):
            conn.execute("UPDATE plans SET state='review' WHERE group_key=?",(row['group_key'],))
