from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('card-record', {'card': 'frozen-wall'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'record-card', {'card': None, 'skill': 'g1', 'board_size': 9, 'minutes': 4, 'owner': 'coach1', 'theme': 'edge'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'card-record', {'card': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'record-card', {'card': 'frozen-wall', 'skill': 'g1', 'board_size': 9, 'minutes': 4, 'owner': 'coach1', 'theme': 'edge'}, role='operator', code='constraint')

    def test_board_examples(self):
        response = self.call('board-examples', {'board_size': 9}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_coach_examples(self):
        response = self.call('coach-examples', {'owner': 'coach1'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_theme_examples(self):
        response = self.call('theme-examples', {'theme': 'edge'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_removed_examples(self):
        response = self.call('removed-examples', {'owner': 'coach1'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_short_examples(self):
        response = self.call('short-examples', {'time': 4}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_challenges_by_grade(self):
        response = self.call('challenges-by-grade', {'board_size': 9}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_reject_off_grid_lesson(self):
        self.rejected(400, 'record-card', {'card': 'frozen-wall', 'skill': 'g1', 'board_size': 10, 'minutes': 4, 'owner': 'coach1', 'theme': 'edge'}, role='operator', code='unsupported_board')
