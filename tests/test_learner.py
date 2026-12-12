from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('learner-record', {'learner': 'Mina'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'enrol-learner', {'learner': None, 'club': 'orchard', 'band': 2, 'weekly': 3, 'interest': 'shape'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'learner-record', {'learner': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'enrol-learner', {'learner': 'Mina', 'club': 'orchard', 'band': 2, 'weekly': 3, 'interest': 'shape'}, role='operator', code='constraint')

    def test_club_roster(self):
        response = self.call('club-roster', {'club': 'orchard'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_learner_interests(self):
        response = self.call('learner-interests', {'club': 'orchard'}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_band_waitlist(self):
        response = self.call('band-waitlist', {'club': 'orchard', 'band': 2}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_weekly_capacity(self):
        response = self.call('weekly-capacity', {'club': 'orchard'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_resting_members(self):
        response = self.call('resting-members', {'club': 'orchard'}, role='operator')
        self.assertEqual(response['count'], 0)

    def test_shortcut_targets(self):
        response = self.call('shortcut-targets', {'interest': 'shape', 'cap': 3}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_reject_old_interest_contract(self):
        self.rejected(409, 'update-preferences', {'learner': 'Mina', 'interest': 'life', 'weekly': 3, 'revision': 2}, role='operator', code='preference_changed')
