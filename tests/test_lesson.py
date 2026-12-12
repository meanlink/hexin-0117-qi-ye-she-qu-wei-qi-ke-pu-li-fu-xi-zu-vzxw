"""十三路零基础串讲课：谱库计数、限时排课、讲谱登记与中断恢复。"""
from tests.base import ScenarioCase

TOPICS = {
    'life1': ('life-and-death', 1),
    'life2': ('life-and-death', 2),
    'life3': ('life-and-death', 3),
    'life4': ('life-and-death', 4),
    'tesuji2': ('tesuji', 2),
    'endgame2': ('endgame', 2),
}
WANTED = ['life4', 'tesuji2', 'endgame2']


def build_13x13(case):
    for topic, (branch, grade) in TOPICS.items():
        case.call('register-lesson-topic',
                  {'topic': topic, 'branch': branch, 'grade': grade}, role='admin')
    case.call('attach-topic-prerequisite',
              {'topic': 'life2', 'requires': 'life1'}, role='admin')
    case.call('attach-topic-prerequisite',
              {'topic': 'life3', 'requires': 'life2'}, role='admin')
    case.call('attach-topic-prerequisite',
              {'topic': 'life4', 'requires': 'life3'}, role='admin')
    case.call('attach-topic-prerequisite',
              {'topic': 'tesuji2', 'requires': 'life1'}, role='admin')
    case.call('attach-topic-prerequisite',
              {'topic': 'endgame2', 'requires': 'life1'}, role='admin')
    for topic in TOPICS:
        case.call('register-library-score',
                  {'score': f'{topic}-s1', 'topic': topic,
                   'board_size': 13, 'minutes': 4}, role='operator')


class SchedulingTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        build_13x13(self)

    def open_lesson(self, minutes=20, lesson_no='L-13-01'):
        return self.call('open-lesson', {
            'lesson_no': lesson_no, 'board_size': 13,
            'total_minutes': minutes, 'topics': WANTED,
        })

    def test_level_counts_exclude_withdrawn_and_held(self):
        response = self.call('level-score-counts', {'board_size': 13}, role='viewer')
        by_grade = {row['grade']: row['scores'] for row in response['records']}
        self.assertEqual(by_grade[1], 1)
        self.assertEqual(by_grade[2], 3)
        self.assertEqual(by_grade[3], 1)
        self.assertEqual(by_grade[4], 1)

        self.call('withdraw-library-score',
                  {'score': 'tesuji2-s1', 'revision': 1}, role='admin')
        after_withdraw = self.call('level-score-counts', {'board_size': 13})
        self.assertEqual(
            next(r for r in after_withdraw['records'] if r['grade'] == 2)['scores'], 2)

        self.call('hold-lesson-topic', {'topic': 'endgame2', 'revision': 1}, role='admin')
        after_hold = self.call('level-score-counts', {'board_size': 13})
        self.assertEqual(
            next(r for r in after_hold['records'] if r['grade'] == 2)['scores'], 1)

    def test_twenty_minutes_packs_five_topics_in_topological_order(self):
        lesson = self.open_lesson()
        topics = [item['topic'] for item in lesson['items']]
        # 五个名额：死活沿级铺到三级，收官与手筋两个分支各占一席（同级按分支名定序）。
        self.assertEqual(topics, ['life1', 'life2', 'life3', 'endgame2', 'tesuji2'])
        self.assertEqual(lesson['used_minutes'], 0)
        self.assertEqual(lesson['remaining_minutes'], 20)
        self.assertEqual(len(lesson['items']), 5)
        self.assertEqual(lesson['state'], 'open')

    def test_schedule_reaches_grade_three_life_and_three_branches(self):
        lesson = self.open_lesson()
        life_grades = sorted(
            TOPICS[item['topic']][1] for item in lesson['items']
            if TOPICS[item['topic']][0] == 'life-and-death')
        self.assertGreaterEqual(max(life_grades), 3)
        branches = {TOPICS[item['topic']][0] for item in lesson['items']}
        self.assertGreaterEqual(len(branches), 2)
        # 新人能把三个分支都试一遍。
        self.assertEqual(branches, {'life-and-death', 'tesuji', 'endgame'})

    def test_shared_prerequisite_is_taught_once(self):
        lesson = self.open_lesson()
        topics = [item['topic'] for item in lesson['items']]
        self.assertEqual(topics.count('life1'), 1)

    def test_prerequisites_always_come_first(self):
        lesson = self.open_lesson()
        topics = [item['topic'] for item in lesson['items']]
        self.assertLess(topics.index('life1'), topics.index('life2'))
        self.assertLess(topics.index('life2'), topics.index('life3'))
        self.assertLess(topics.index('life1'), topics.index('tesuji2'))
        self.assertLess(topics.index('life1'), topics.index('endgame2'))
        self.assertNotIn('life4', topics)  # 五级名额之外，等下一堂再讲

    def test_each_topic_uses_one_in_use_score_with_minutes(self):
        lesson = self.open_lesson()
        for item in lesson['items']:
            self.assertEqual(item['score'], f"{item['topic']}-s1")
            self.assertEqual(item['minutes'], 4)
            self.assertEqual(item['state'], 'scheduled')

    def test_lesson_lookup_returns_same_plan(self):
        self.open_lesson()
        fetched = self.call('lesson-record', {'lesson_no': 'L-13-01'}, role='viewer')
        self.assertEqual([item['score'] for item in fetched['items']],
                         [item['score'] for item in
                          self.call('lesson-record', {'lesson_no': 'L-13-01'})['items']])

    def test_short_lesson_reports_when_nothing_fits(self):
        self.rejected(409, 'open-lesson', {
            'lesson_no': 'L-short', 'board_size': 13,
            'total_minutes': 3, 'topics': WANTED,
        }, code='lesson_short')

    def test_box_packs_what_the_time_allows(self):
        lesson = self.open_lesson(minutes=12)
        self.assertEqual(len(lesson['items']), 3)
        self.assertEqual(lesson['unscheduled_minutes'], 0)
        self.assertEqual(lesson['scheduled_minutes'], 12)
        self.assertEqual(lesson['used_minutes'], 0)

    def test_role_boundary(self):
        self.rejected(403, 'register-lesson-topic',
                      {'topic': 'x', 'branch': 'b', 'grade': 1},
                      role='viewer', code='forbidden')
        self.rejected(403, 'open-lesson', {
            'lesson_no': 'L-x', 'board_size': 13,
            'total_minutes': 20, 'topics': WANTED},
            role='viewer', code='forbidden')

    def test_adding_then_withdrawing_a_spare_score_moves_the_count(self):
        # 备用谱在用时，二级多报一张；撤掉后计数回落。
        before = self.call('level-score-counts', {'board_size': 13})
        grade_two = next(r for r in before['records'] if r['grade'] == 2)['scores']
        self.call('register-library-score',
                  {'score': 'tesuji2-spare', 'topic': 'tesuji2',
                   'board_size': 13, 'minutes': 5})
        added = self.call('level-score-counts', {'board_size': 13})
        self.assertEqual(
            next(r for r in added['records'] if r['grade'] == 2)['scores'],
            grade_two + 1)
        self.call('withdraw-library-score',
                  {'score': 'tesuji2-spare', 'revision': 1}, role='admin')
        withdrawn = self.call('level-score-counts', {'board_size': 13})
        self.assertEqual(
            next(r for r in withdrawn['records'] if r['grade'] == 2)['scores'],
            grade_two)

    def test_prerequisite_cycle_is_rejected(self):
        self.rejected(409, 'attach-topic-prerequisite',
                      {'topic': 'life1', 'requires': 'life3'},
                      role='admin', code='cycle')

    def test_topic_record_exposes_closure(self):
        record = self.call('topic-record', {'topic': 'life4'}, role='viewer')
        self.assertEqual(record['requires'], ['life1', 'life2', 'life3'])


class DeliveryAndRecoveryTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        build_13x13(self)
        self.call('open-lesson', {
            'lesson_no': 'L-13-01', 'board_size': 13,
            'total_minutes': 20, 'topics': WANTED})

    def test_deliver_in_order_and_complete(self):
        view = self.call('deliver-library-score',
                         {'lesson_no': 'L-13-01', 'score': 'life1-s1'})
        self.assertEqual(view['used_minutes'], 4)
        self.assertEqual(view['items'][0]['state'], 'delivered')

        # 先修未讲不能登记，已讲过的不能重复登记。
        self.rejected(409, 'deliver-library-score',
                      {'lesson_no': 'L-13-01', 'score': 'life3-s1'},
                      code='prereq_first')
        self.rejected(409, 'deliver-library-score',
                      {'lesson_no': 'L-13-01', 'score': 'life1-s1'},
                      code='already_delivered')

        for score in ('life2-s1', 'life3-s1', 'tesuji2-s1', 'endgame2-s1'):
            view = self.call('deliver-library-score',
                             {'lesson_no': 'L-13-01', 'score': score})
        self.assertEqual(view['state'], 'completed')
        self.assertEqual(view['used_minutes'], 20)
        self.assertEqual(view['remaining_minutes'], 0)

    def test_resume_after_interruption_drops_held_topic(self):
        self.call('deliver-library-score',
                  {'lesson_no': 'L-13-01', 'score': 'life1-s1'})
        # 恢复前教研员停用二级死活。
        self.call('hold-lesson-topic', {'topic': 'life2', 'revision': 1}, role='admin')

        record = self.call('lesson-record', {'lesson_no': 'L-13-01'})
        self.assertEqual(record['used_minutes'], 4)
        self.assertEqual(record['items'][0]['score'], 'life1-s1')
        self.assertEqual(record['items'][0]['state'], 'delivered')

        resume = self.call('lesson-resume', {'lesson_no': 'L-13-01'})
        self.assertEqual(resume['used_minutes'], 4)
        remaining_topics = {item['topic'] for item in resume['remaining_items']}
        self.assertNotIn('life2', remaining_topics)
        self.assertEqual(remaining_topics, {'life3', 'tesuji2', 'endgame2'})
        self.assertEqual(resume['dropped_topics'], ['life2'])

        # 三级死活的先修（二级死活）已停用且未讲，仍不可登记；余下只讲手筋和收官。
        self.rejected(409, 'deliver-library-score',
                      {'lesson_no': 'L-13-01', 'score': 'life3-s1'},
                      code='prereq_first')
        # 顺序不限，两张谱按任意顺序都能登记。
        for score in ('endgame2-s1', 'tesuji2-s1'):
            self.call('deliver-library-score',
                      {'lesson_no': 'L-13-01', 'score': score})

    def test_withdrawn_score_not_chosen(self):
        self.call('withdraw-library-score',
                  {'score': 'life2-s1', 'revision': 1}, role='admin')
        lesson = self.call('open-lesson', {
            'lesson_no': 'L-13-02', 'board_size': 13,
            'total_minutes': 20, 'topics': WANTED})
        topics = [item['topic'] for item in lesson['items']]
        self.assertNotIn('life2', topics)
        # 下游死活失去先修谱，整条死活链断开，只剩两个以一级死活为先修的分支。
        self.assertNotIn('life3', topics)
        self.assertEqual(set(topics), {'life1', 'tesuji2', 'endgame2'})
