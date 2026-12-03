"""Offline, fail-closed planning for the owner-created Hugging Face bucket.

This module cannot authenticate evidence, authorize uploads or make network calls.
The caller must supply independently verified, current account-wide facts.
"""
from datetime import datetime, timezone

GB = 1_000_000_000
BUCKET = 'gian00/Gianluca'
REQUIRED = ('inventory_complete', 'private_verified', 'write_verified',
            'free_quota_verified', 'zero_incremental_cost_verified')


def plan(snapshot, pending_bytes, now=None):
    now = now or datetime.now(timezone.utc)
    reasons = []
    if type(pending_bytes) is not int or pending_bytes < 0:
        raise ValueError('invalid pending bytes')
    if not isinstance(snapshot, dict):
        raise ValueError('invalid snapshot')
    if snapshot.get('bucket') != BUCKET:
        reasons.append('unexpected_bucket')
    for key in REQUIRED:
        if snapshot.get(key) is not True:
            reasons.append(key)
    try:
        stamp = datetime.fromisoformat(snapshot['observed_at'].replace('Z', '+00:00'))
        if not 0 <= (now - stamp).total_seconds() <= 3600:
            reasons.append('stale_inventory')
    except (KeyError, AttributeError, TypeError, ValueError):
        reasons.append('invalid_inventory_timestamp')
    used, quota = snapshot.get('account_bytes'), snapshot.get('free_quota_bytes')
    projected = limit = None
    if type(used) is not int or used < 0 or type(quota) is not int or quota <= 0:
        reasons.append('invalid_account_capacity')
    else:
        projected = used + pending_bytes
        limit = min(95 * GB, quota)
        if projected >= limit:
            reasons.append('capacity_hold')
    status = 'HOLD' if reasons else 'WARN' if projected >= 80 * GB else 'OK'
    return {'bucket': BUCKET, 'status': status, 'reasons': reasons,
            'pending_bytes': pending_bytes, 'projected_account_bytes': projected,
            'hold_at_bytes': limit, 'upload_authorized': False,
            'note': 'Offline planning only; no upload or billing authorization.'}
