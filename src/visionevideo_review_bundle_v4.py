"""Join existing read-only V4 modules for one explicitly identified candidate.
No external writes, network, approval or media validation.
"""
import argparse
import json
from pathlib import Path
from context_journal_v1 import replay
from repair_triage_v1 import triage
from version_identity import inspect, SHA
from visionevideo_shadow_v4 import shadow


def review(index, cache, journal, registry, root, *, expected_head, target, stage,
           rights_state, issues):
    fields = {'work_id', 'variant', 'version', 'sha256'}
    if not isinstance(target, dict) or set(target) != fields:
        raise ValueError('Exact candidate identity required')
    if not all(isinstance(v, str) and v.strip() for v in target.values()) or not SHA.fullmatch(target['sha256']):
        raise ValueError('Invalid candidate identity')
    if not isinstance(expected_head, str) or not SHA.fullmatch(expected_head):
        raise ValueError('Externally pinned journal head required')
    if not isinstance(issues, list):
        raise ValueError('Issues must be a list')
    bound = []
    for issue in issues:
        if not isinstance(issue, dict) or set(issue) != {'target', 'kind', 'evidence_ref', 'evidence_state'}:
            raise ValueError('Invalid bound issue')
        if issue['target'] != target:
            raise ValueError('Issue identity mismatch')
        bound.append({k: v for k, v in issue.items() if k != 'target'})
    history = replay(journal, expected_head)
    identity = inspect(registry, target['work_id'], target['variant'])
    context = shadow(index, cache, history['records'], root, format=target['variant'],
                     video_id=target['work_id'], version=target['version'])
    matched = any(c['sha256'] == target['sha256'] for c in identity['candidates'])
    # A caller-supplied version and hash match are not proof of the canonical version.
    # Never act on stale policy, unknown identity or an unverified candidate.
    blocked = []
    if not matched:
        blocked.append('CANDIDATE_HASH_NOT_DOCUMENTED')
    if context['changed_or_missing_sources']:
        blocked.append('POLICY_SOURCE_REVIEW_REQUIRED')
    proposal = None if blocked else triage(stage=stage, issues=bound, rights_state=rights_state)
    return {'schema': 'visionevideo-review-bundle-v4', 'target': dict(target),
            'status': 'REVIEW_REQUIRED' if blocked else 'ADVISORY_ONLY',
            'blockers': blocked, 'identity': identity, 'context': context,
            'journal_head': history['head'], 'repair_proposal': proposal,
            'candidate_hash_documented': matched, 'version_hash_binding_verified': False,
            'memory_sha_bound': False, 'evidence_authenticated': False,
            'bytes_verified': False, 'master_selected': False, 'qa_executed': False,
            'preserve_original': True, 'production_authorized': False,
            'publication_authorized': False, 'repair_executed': False,
            'rules_changed': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True, help='Root of source snapshot to verify')
    for name in ('index', 'cache', 'journal', 'registry', 'request'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--expected-head', required=True)
    a = p.parse_args()
    def load(path):
        return json.loads(path.read_text(encoding='utf-8'))
    request = load(a.request)
    if not isinstance(request, dict) or set(request) != {'target', 'stage', 'rights_state', 'issues'}:
        raise ValueError('Invalid request schema')
    result = review(load(a.index), load(a.cache), load(a.journal), load(a.registry),
                    a.root, expected_head=a.expected_head, **request)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
