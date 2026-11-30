"""Append-only proposal journal. No trusted approval or production authority."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from contextual_feedback_v1 import validate, nonempty

GENESIS = '0' * 64
SCHEMA = 'context-journal-v1'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def replay(journal, expected_head=None):
    if not isinstance(journal, dict) or set(journal) != {'schema', 'events'} or journal['schema'] != SCHEMA:
        raise ValueError('Invalid journal')
    if not isinstance(journal['events'], list):
        raise ValueError('Events must be a list')
    head, records = GENESIS, {}
    for i, event in enumerate(journal['events'], 1):
        if not isinstance(event, dict) or set(event) != {'seq', 'prev', 'action', 'payload', 'hash'}:
            raise ValueError('Invalid event')
        body = {k: v for k, v in event.items() if k != 'hash'}
        if type(event['seq']) is not int or event['seq'] != i or event['prev'] != head or digest(body) != event['hash']:
            raise ValueError('Broken event chain')
        p = event['payload']
        if event['action'] == 'propose':
            validate(p)
            if p['state'] != 'pending' or p['approval_ref'] is not None or p['id'] in records:
                raise ValueError('Only unique pending proposals permitted')
            records[p['id']] = copy.deepcopy(p)
        elif event['action'] == 'retire':
            if not isinstance(p, dict) or set(p) != {'id', 'state', 'reason', 'source'}:
                raise ValueError('Invalid retirement')
            if not all(nonempty(p[k]) for k in p) or p['state'] not in {'superseded', 'rejected'}:
                raise ValueError('Invalid retirement state')
            if p['id'] not in records or records[p['id']]['state'] != 'pending':
                raise ValueError('Unknown or already retired proposal')
            records[p['id']]['state'] = p['state']
        else:
            raise ValueError('Unsupported action; promotion is not implemented')
        head = event['hash']
    if expected_head is not None and head != expected_head:
        raise ValueError('Journal head mismatch')
    return {'head': head, 'records': list(records.values()), 'event_count': len(journal['events']),
            'approval_authenticated': False, 'rules_changed': False, 'publication_authorized': False}


def append(journal, *, expected_head, action, payload):
    if not nonempty(expected_head):
        raise ValueError('Expected head required')
    replay(journal, expected_head)
    candidate = copy.deepcopy(journal)
    body = {'seq': len(candidate['events']) + 1, 'prev': expected_head,
            'action': action, 'payload': copy.deepcopy(payload)}
    candidate['events'].append(dict(body, hash=digest(body)))
    replay(candidate)
    return candidate


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('journal', type=Path)
    p.add_argument('--expected-head')
    a = p.parse_args()
    print(json.dumps(replay(json.loads(a.journal.read_text(encoding='utf-8')), a.expected_head),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
