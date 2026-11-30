"""Pure repair proposals; evidence labels are supplied, not authenticated here."""
BLOCKING = {'missing_audio','unintelligible_voice','playback_failed','wrong_work','rights_violation'}
METADATA = {'caption_missing','required_credit_missing','metadata_wrong'}
REVIEW = {'audio_metric_alert','weak_hook','artistic_feedback','low_views','quarantine','rights_unknown'}


def triage(*, stage, issues, rights_state):
    if stage not in {'trial','private_master','approved_master','scheduled','published'}:
        raise ValueError('Unknown stage')
    if rights_state not in {'cleared','unknown','quarantine','violation'}:
        raise ValueError('Unknown rights state')
    if not isinstance(issues, list):
        raise ValueError('Issues must be a list')
    tasks = []
    protected = stage in {'approved_master','scheduled','published'}
    hold = rights_state != 'cleared'
    if rights_state == 'violation':
        tasks.append({'action':'URGENT_RIGHTS_REVIEW','issue':'rights_violation'})
    elif hold:
        tasks.append({'action':'VERIFY_RIGHTS_BEFORE_NEW_EXPORT','issue':rights_state})
    for issue in issues:
        if not isinstance(issue, dict) or set(issue) != {'kind','evidence_ref','evidence_state'}:
            raise ValueError('Invalid issue')
        k, ref, state = issue['kind'], issue['evidence_ref'], issue['evidence_state']
        if k not in BLOCKING | METADATA | REVIEW or state not in {'documented','unverified'}:
            raise ValueError('Invalid issue classification')
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError('Evidence reference required')
        if state == 'unverified':
            action = 'VERIFY_BEFORE_REPAIR'
        elif k in BLOCKING:
            action = 'URGENT_TARGETED_REVIEW' if protected else 'PROPOSE_TARGETED_REPAIR'
            hold = True
        elif k in METADATA:
            action = 'PROPOSE_METADATA_ONLY'
            hold = True
        else:
            action = 'REVIEW_ONLY_NO_REMAKE'
            if k in {'quarantine','rights_unknown'}:
                hold = True
        if k in BLOCKING | METADATA | {'quarantine','rights_unknown'} and state == 'unverified':
            hold = True
        tasks.append({'action':action,'issue':k,'evidence_ref':ref})
    return {'tasks':tasks, 'preserve_original':True, 'protected_reference':protected,
            'new_export_hold':hold, 'scheduled_review_required':stage=='scheduled' and hold,
            'publication_authorized':False, 'repair_executed':False,
            'evidence_authenticated':False, 'rules_changed':False}
