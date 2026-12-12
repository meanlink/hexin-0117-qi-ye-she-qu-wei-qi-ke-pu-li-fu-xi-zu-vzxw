from tests.base import ScenarioCase


class BusinessTests(ScenarioCase):
    def test_read_installed_business_record(self):
        response = self.call('note-record', {'note': 'd12'}, role='viewer')
        self.assertEqual(response['found'], True)

    def test_reject_nonconforming_field(self):
        self.rejected(400, 'log-lesson', {'note': None, 'learner': 'Mina', 'skill': 'g0', 'day': 3, 'points': 90, 'source': 'tutor1'}, role='operator', code='invalid_input')

    def test_reject_missing_reference(self):
        self.rejected(404, 'note-record', {'note': 'not-registered'}, role='viewer', code='missing_record')

    def test_reject_duplicate_business_key(self):
        self.rejected(409, 'log-lesson', {'note': 'd12', 'learner': 'Mina', 'skill': 'g0', 'day': 3, 'points': 90, 'source': 'tutor1'}, role='operator', code='constraint')

    def test_student_proofs(self):
        response = self.call('student-proofs', {'learner': 'Mina'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_proof_owners(self):
        response = self.call('proof-owners', {'skill': 'g0'}, role='operator')
        self.assertEqual(response['count'], 1)

    def test_approved_proofs(self):
        response = self.call('approved-proofs', {'learner': 'Mina', 'min': 80}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_withdrawn_proofs(self):
        response = self.call('withdrawn-proofs', {'learner': 'Mina'}, role='admin')
        self.assertEqual(response['count'], 0)

    def test_evidence_age(self):
        response = self.call('evidence-age', {'learner': 'Mina', 'day': 6}, role='viewer')
        self.assertEqual(response['count'], 1)

    def test_exclude_future_prereq(self):
        response = self.call('evidence-for-day', {'learner': 'Mina', 'day': 1}, role='viewer')
        self.assertEqual(response['proofs'], 0)
