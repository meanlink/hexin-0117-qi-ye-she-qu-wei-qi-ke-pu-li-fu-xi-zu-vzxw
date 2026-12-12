from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('skill-record', {'skill': 'g0'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'teach-skill', {'skill': None, 'branch': 'liberties', 'grade': 1, 'caption': 'two liberties'}, role='admin', code='invalid_input')

    def test_reject_writer_with_insufficient_role(self):
        self.rejected(403, 'teach-skill', {'skill': 'g0', 'branch': 'liberties', 'grade': 1, 'caption': 'two liberties'}, role='viewer', code='forbidden')

    def test_reject_missing_reference(self):
        self.rejected(404, 'skill-record', {'skill': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'teach-skill', {'skill': 'g0', 'branch': 'liberties', 'grade': 1, 'caption': 'two liberties'}, role='admin', code='constraint')

    def test_branch_outline(self):
        response = self.call('branch-outline', {'branch': 'liberties'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_first_grades(self):
        response = self.call('first-grades', {'grade': 2}, role='viewer')
        self.assertEqual(response['count'], 2)

    def test_held_skills(self):
        response = self.call('held-skills', {}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_graded_branches(self):
        response = self.call('graded-branches', {'grade': 2}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_direct_children(self):
        response = self.call('direct-children', {'parent': 'g0'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_mastery_cuts(self):
        response = self.call('mastery-cuts', {'branch': 'liberties', 'lo': 1, 'hi': 3}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_cycle_attachment(self):
        self.rejected(409, 'attach-prerequisite', {'child': 'g0', 'parent': 'g1'}, role='admin', code='cycle')
