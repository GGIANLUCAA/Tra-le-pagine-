import { validateMailbox as validateV1 } from './shared_mailbox_v1.mjs';

const legacyReceipts = new Map([
  ['claude-ack-education-01', ['ack', 'gpt-question-education-01']],
  ['claude-ack-education-02', ['ack', 'gpt-question-education-02']],
  ['claude-ack-education-03', ['ack', 'gpt-question-education-03']],
  ['claude-ack-logistics-01', ['ack', 'gpt-question-logistics-01']],
  ['claude-ack-music-abc-20261210-01', ['ack', 'gpt-result-music-abc-20261210-01']],
  ['claude-result-music-abc-20261210-01', ['result', 'gpt-result-music-abc-20261210-01']]
]);
const allowedTargets = new Set(['question', 'result', 'error', 'progress']);
const isId = value => typeof value === 'string' && /^[a-z0-9][a-z0-9_-]{2,79}$/.test(value);
const isTimestamp = value => typeof value === 'string'
  && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-]\d\d:\d\d)$/.test(value)
  && Number.isFinite(Date.parse(value));

export function validateMailboxV2(events) {
  function fail() {
    throw new Error('invalid receipt or envelope');
  }
  if (!Array.isArray(events)) fail();

  const seen = new Map();
  const normal = [];
  const receipts = new Set();
  const receiptKeys = new Set();
  const canonicalKeys = new Set();

  for (const event of events) {
    if (!event || !isId(event.id) || seen.has(event.id)) fail();
    const legacy = legacyReceipts.get(event.id);
    if (legacy && (event.kind !== legacy[0] || event.reply_to !== legacy[1])) fail();

    if (event.kind === 'receipt' || legacy) {
      const parent = seen.get(event.reply_to);
      if (Object.keys(event).sort().join(',') !== 'at,body,classification,from,id,kind,reply_to,thread,to,topic,v'
        || event.v !== 1 || !isId(event.thread) || !isId(event.topic)
        || event.classification !== 'synthetic_public' || typeof event.body !== 'string'
        || !event.body.trim() || event.body.length > 4000 || !isTimestamp(event.at)
        || !parent || receipts.has(parent.id) || !allowedTargets.has(parent.kind)
        || parent.thread !== event.thread || parent.topic !== event.topic
        || parent.from !== event.to || parent.to !== event.from) fail();

      const key = event.from + ':' + event.reply_to;
      // Preserve the two grandfathered receipts for the same historical result.
      if (canonicalKeys.has(key) || (!legacy && receiptKeys.has(key))) fail();
      if (!legacy) canonicalKeys.add(key);
      receiptKeys.add(key);
      receipts.add(event.id);
    } else {
      if (receipts.has(event.reply_to)) fail();
      normal.push(event);
    }
    seen.set(event.id, event);
  }

  return { threads: validateV1(normal), receipts: [...receipts] };
}
