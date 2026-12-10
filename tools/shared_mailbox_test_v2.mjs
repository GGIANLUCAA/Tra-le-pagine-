import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { validateMailboxV2 } from './shared_mailbox_v2.mjs';

const directory = new URL('../communication/messages/', import.meta.url);
const history = new Map(readdirSync(directory).filter(name => name.endsWith('.json')).map(name => {
  const event = JSON.parse(readFileSync(new URL(name, directory), 'utf8'));
  assert.equal(name, event.id + '.json');
  return [event.id, event];
}));

const ordered = [];
const delivered = new Set();
const visiting = new Set();
function visit(id) {
  if (delivered.has(id)) return;
  assert.ok(!visiting.has(id), 'cycle in reply chain');
  const event = history.get(id);
  assert.ok(event, 'missing parent ' + id);
  visiting.add(id);
  if (event.reply_to !== null) visit(event.reply_to);
  visiting.delete(id);
  delivered.add(id);
  ordered.push(event);
}
// Timestamps break ties among otherwise unrelated events in this historical snapshot.
const order = [...history.values()].sort((a, b) =>
  Date.parse(a.at) - Date.parse(b.at) || Number(b.kind === 'ack') - Number(a.kind === 'ack')
  || a.id.localeCompare(b.id)
);
for (const event of order) visit(event.id);

validateMailboxV2(ordered);
const revision22 = ordered.filter(event => Date.parse(event.at) <= Date.parse('2026-12-11T00:12:00+01:00'));
const baseline = validateMailboxV2(revision22);
assert.equal(revision22.length, 53);
assert.equal(baseline.threads.length, 13);
assert.ok(baseline.threads.every(thread => thread.status === 'closed' && thread.open_questions === 0));
assert.equal(baseline.receipts.length, 6);
assert.equal(new Set(baseline.receipts).size, 6);

const legacy = history.get('claude-ack-education-01');
const duplicate = { ...legacy, id: 'demo-duplicate-receipt', kind: 'receipt' };
const legacyIndex = ordered.indexOf(legacy);
assert.throws(() => validateMailboxV2([...ordered, duplicate]), /invalid receipt/);
assert.throws(() => validateMailboxV2([
  ...ordered.slice(0, legacyIndex), duplicate, ...ordered.slice(legacyIndex)
]), /invalid receipt/);

const request = {
  v: 1, id: 'demo-receipt-pilot', thread: 'demo-receipt-pilot', kind: 'request',
  from: 'GPT', to: 'Muse', topic: 'demo-pilot', at: '2026-12-11T00:20:00+01:00',
  reply_to: null, classification: 'synthetic_public', body: 'Synthetic envelope'
};
const response = (kind, replyTo) => ({
  ...request, id: 'demo-pilot-' + kind, kind, from: 'Muse', to: 'GPT', reply_to: replyTo
});
const receipt = target => ({ ...request, id: target.id + '-receipt', kind: 'receipt', reply_to: target.id });
const ack = response('ack', request.id);
for (const kind of ['question', 'progress', 'result', 'error']) {
  const target = response(kind, request.id);
  const thread = [request, ack, target];
  const confirmation = receipt(target);
  const projected = validateMailboxV2([...thread, confirmation]);
  assert.deepEqual(projected.threads, validateMailboxV2(thread).threads);
  assert.deepEqual(projected.receipts, [confirmation.id]);
  assert.throws(() => validateMailboxV2([...thread, confirmation, confirmation]), /invalid receipt/);
  assert.throws(() => validateMailboxV2([...thread, confirmation, response('progress', confirmation.id)]), /invalid receipt/);
  assert.throws(() => validateMailboxV2([...thread, { ...confirmation, topic: 'different-topic' }]), /invalid receipt/);
  assert.throws(() => validateMailboxV2([...thread, { ...confirmation, from: 'Muse', to: 'GPT' }]), /invalid receipt/);
  assert.throws(() => validateMailboxV2([...thread, { ...confirmation, at: [confirmation.at] }]), /invalid receipt/);
}
assert.throws(() => validateMailboxV2([request, ack, receipt(request)]), /invalid receipt/);
assert.doesNotThrow(() => validateMailboxV2([{ ...request, id: 'constructor', thread: 'constructor' }]));

console.log('PASS mailbox V2: 53 historical messages, 13 closed threads, 6 legacy receipts, 4 receipt targets and invalid cases');
