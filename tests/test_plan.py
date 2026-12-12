from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_reject_nonconforming_field(self):
        self.rejected(400, 'issue-cards', {'group_key': None, 'learner': 'Mina', 'day': 6, 'minutes': 8, 'board_size': 9}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'plan-record', {'group_key': 'not-registered'}, role='viewer', code='missing_record')

    def test_student_sets(self):
        response = self.call('student-sets', {'learner': 'Mina'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_delivered_members(self):
        response = self.call('delivered-members', {'group_key': 'wk2'}, role='viewer')
        self.assertEqual(response['count'], 0)

    def test_skill_exposure(self):
        response = self.call('skill-exposure', {}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_held_sets(self):
        response = self.call('held-sets', {}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_school_load(self):
        response = self.call('school-load', {'learner': 'Mina'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_reject_missing_prerequisite_early_group(self):
        self.rejected(409, 'issue-cards', {'group_key': 'wk2', 'learner': 'Mina', 'day': 1, 'minutes': 8, 'board_size': 9}, role='operator', code='no_safe_cards')

    def test_exclude_repeat_during_coaching_week(self):
        response = self.call('issue-cards', {'group_key': 'wk2', 'learner': 'Mina', 'day': 6, 'minutes': 8, 'board_size': 9}, role='operator')

        response = self.call('suggest-review', {'group_key': 'wk2', 'learner': 'Mina', 'day': 7, 'minutes': 8, 'board_size': 9}, role='viewer')
        self.assertEqual(response['reason'], 'needs_prereq')
