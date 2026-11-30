"""Read-only identity bridge for the existing ArtVision registry; no approval inference."""
import re

VARIANTS = {'cinema_standard', 'cinema_museum', 'critico_standard', 'critico_museum'}
SHA = re.compile(r'[0-9a-f]{64}')


def inspect(registry, work_id, variant):
    if registry.get('schema') != 'artvision-master-registry-v1':
        raise ValueError('Unknown registry schema')
    if variant not in VARIANTS:
        raise ValueError('Unsupported variant; no implicit mapping')
    if not isinstance(work_id, str) or not work_id.strip():
        raise ValueError('Exact registry ID required')
    works = registry.get('works')
    if not isinstance(works, list) or not all(isinstance(w, dict) for w in works):
        raise ValueError('Malformed works')
    matches = [w for w in works if w.get('id') == work_id]
    result = dict(work_id=work_id, variant=variant, status='IDENTITY_REVIEW_REQUIRED',
                  candidates=[], site_hints=[], master_selected=False,
                  bytes_verified=False, publication_authorized=False)
    if len(matches) != 1:
        result['reason'] = 'MISSING_OR_AMBIGUOUS_WORK'
        return result
    work = matches[0]
    if work.get('excluded') is not False:
        result['reason'] = 'WORK_EXCLUDED_OR_UNKNOWN'
        return result
    slot = work.get('variants', {}).get(variant)
    if not isinstance(slot, dict) or not isinstance(slot.get('evidence'), list):
        raise ValueError('Missing variant evidence')
    result['site_hints'] = slot.get('site_candidates', [])
    for ev in slot['evidence']:
        if not isinstance(ev, dict):
            raise ValueError('Malformed evidence')
        sha = ev.get('sha256')
        if ev.get('classification') == 'render_documentato' and isinstance(sha, str) and SHA.fullmatch(sha):
            result['candidates'].append(dict(sha256=sha, source=ev.get('source'), status_claim=ev.get('status_claim')))
    hashes = {x['sha256'] for x in result['candidates']}
    result['reason'] = ('MULTIPLE_DOCUMENTED_HASHES' if len(hashes) > 1 else
                        'DOCUMENTED_HASH_NOT_MASTER_PROOF' if hashes else 'NO_DOCUMENTED_HASH')
    return result
