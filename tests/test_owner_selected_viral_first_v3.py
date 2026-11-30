import copy
import unittest
from tools.meta_reels_editorial_v3 import check, DIMENSIONS
from tools.meta_reels_worker_v3 import digest

B = {'schema': 1, 'source_runs': {'reels': 123}, 'limitations': ['historical only']}


def fixture():
    project = {'format': 'artvision_critico', 'work_id': 'test-work', 'topic': 'The requested painting',
               'editorial_plan': {'audience_research': {'selection_mode': 'user_specified',
                   'explicit_user_instruction': 'Produce this painting', 'selected_work': 'The requested painting',
                   'candidates': [{'work': 'The requested painting', 'artist': 'Example artist'}]}}}
    plan = dict(schema=1, stage='plan', format='critico', work_id='test-work',
                project_topic=project['topic'], project_digest=digest(project),
                selection_mode='user_specified', selected_work=project['topic'],
                benchmark_digest=digest(B), benchmark_claim='HISTORICAL_HYPOTHESIS_ONLY', alternatives=[])
    for key in ('audience', 'promise', 'payoff', 'subject_choice', 'benchmark_application', 'benchmark_limit'):
        plan[key] = 'Specific synthetic example for testing'
    plan['dimensions'] = {key: dict(choice='Specific synthetic editorial choice',
                                   reason='Specific synthetic reason for choice', status='planned') for key in DIMENSIONS}
    return plan, project


class OwnerSelectedTests(unittest.TestCase):
    def test_exact_bound_request(self):
        p, j = fixture(); r = check(p, B, project=j)
        self.assertEqual(r['decision'], 'REVIEW_DOCUMENTED')
        self.assertIn('OWNER_SELECTED_PRE_RENDER_ONLY', r['warnings'])
        self.assertFalse(r['automatic_approval'])

    def test_without_project(self):
        p, j = fixture()
        self.assertIn('CANDIDATE_COMPARISON', check(p, B)['errors'])

    def test_free_selection(self):
        p, j = fixture(); j['editorial_plan']['audience_research']['selection_mode'] = 'research_selected'
        p['project_digest'] = digest(j)
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_missing_instruction(self):
        p, j = fixture(); j['editorial_plan']['audience_research']['explicit_user_instruction'] = ''
        p['project_digest'] = digest(j)
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_changed_project(self):
        p, j = fixture(); j['extra'] = 'changed'
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_wrong_work(self):
        p, j = fixture(); p['selected_work'] = 'Another painting'
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_no_candidate(self):
        p, j = fixture(); j['editorial_plan']['audience_research']['candidates'] = []
        p['project_digest'] = digest(j)
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_release_not_exempt(self):
        p, j = fixture(); p['stage'] = 'release'
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, {}, {}, project=j)['errors'])

    def test_other_checks_retained(self):
        p, j = fixture(); p['benchmark_claim'] = 'GUARANTEED'; del p['dimensions']['opening']
        errors = check(p, B, project=j)['errors']
        self.assertIn('BENCHMARK_OVERCLAIM', errors)
        self.assertIn('MISSING_OPENING', errors)

    def test_invalid_alternatives_not_exempt(self):
        p, j = fixture(); p['alternatives'] = [{}]
        self.assertIn('CANDIDATE_COMPARISON', check(p, B, project=j)['errors'])

    def test_legacy_valid_alternative(self):
        p, j = fixture(); p.pop('selection_mode'); p['alternatives'] = [dict(work='Alternative synthetic work', why_not='Specific comparison of subject')]
        self.assertEqual(check(p, B)['decision'], 'REVIEW_DOCUMENTED')


if __name__ == '__main__':
    unittest.main()
