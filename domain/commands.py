"""业务命令和角色边界。"""
from domain import skill, learner, card, note, plan

OPERATIONS = {
    'teach-skill': (skill.teach_skill, ('admin',)),
    'skill-record': (skill.skill_record, ('viewer', 'operator', 'admin')),
    'branch-outline': (skill.branch_outline, ('viewer', 'operator', 'admin')),
    'first-grades': (skill.first_grades, ('viewer', 'operator', 'admin')),
    'held-skills': (skill.held_skills, ('admin',)),
    'graded-branches': (skill.graded_branches, ('viewer', 'operator', 'admin')),
    'direct-children': (skill.direct_children, ('viewer', 'operator', 'admin')),
    'mastery-cuts': (skill.mastery_cuts, ('operator', 'admin')),
    'hold-skill': (skill.hold_skill, ('admin',)),
    'attach-prerequisite': (skill.attach_prerequisite, ('admin',)),
    'enrol-learner': (learner.enrol_learner, ('operator', 'admin')),
    'learner-record': (learner.learner_record, ('viewer', 'operator', 'admin')),
    'club-roster': (learner.club_roster, ('viewer', 'operator', 'admin')),
    'learner-interests': (learner.learner_interests, ('viewer', 'operator', 'admin')),
    'band-waitlist': (learner.band_waitlist, ('viewer', 'operator', 'admin')),
    'weekly-capacity': (learner.weekly_capacity, ('operator', 'admin')),
    'resting-members': (learner.resting_members, ('operator', 'admin')),
    'shortcut-targets': (learner.shortcut_targets, ('viewer', 'operator', 'admin')),
    'pause-lessons': (learner.pause_lessons, ('operator', 'admin')),
    'update-preferences': (learner.update_preferences, ('operator', 'admin')),
    'record-card': (card.record_card, ('operator', 'admin')),
    'card-record': (card.card_record, ('viewer', 'operator', 'admin')),
    'board-examples': (card.board_examples, ('viewer', 'operator', 'admin')),
    'coach-examples': (card.coach_examples, ('operator', 'admin')),
    'theme-examples': (card.theme_examples, ('viewer', 'operator', 'admin')),
    'removed-examples': (card.removed_examples, ('operator', 'admin')),
    'short-examples': (card.short_examples, ('viewer', 'operator', 'admin')),
    'challenges-by-grade': (card.challenges_by_grade, ('operator', 'admin')),
    'retire-example': (card.retire_example, ('admin',)),
    'log-lesson': (note.log_lesson, ('operator', 'admin')),
    'note-record': (note.note_record, ('viewer', 'operator', 'admin')),
    'student-proofs': (note.student_proofs, ('operator', 'admin')),
    'proof-owners': (note.proof_owners, ('operator', 'admin')),
    'approved-proofs': (note.approved_proofs, ('viewer', 'operator', 'admin')),
    'withdrawn-proofs': (note.withdrawn_proofs, ('admin',)),
    'evidence-age': (note.evidence_age, ('viewer', 'operator', 'admin')),
    'invalidate-proof': (note.invalidate_proof, ('admin',)),
    'evidence-for-day': (note.evidence_for_day, ('viewer', 'operator', 'admin')),
    'issue-cards': (plan.issue_cards, ('operator', 'admin')),
    'plan-record': (plan.plan_record, ('viewer', 'operator', 'admin')),
    'student-sets': (plan.student_sets, ('viewer', 'operator', 'admin')),
    'delivered-members': (plan.delivered_members, ('viewer', 'operator', 'admin')),
    'skill-exposure': (plan.skill_exposure, ('operator', 'admin')),
    'held-sets': (plan.held_sets, ('admin',)),
    'school-load': (plan.school_load, ('operator', 'admin')),
    'suggest-review': (plan.suggest_review, ('viewer', 'operator', 'admin')),
}

# Business decisions must be recomputed against current revisions and controls.
NO_REPLAY = frozenset(OPERATIONS)


def worker_once(conn):
    plan.expire_sets(conn)
