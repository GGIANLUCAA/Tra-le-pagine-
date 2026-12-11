const token = process.env.COUNCIL_PLAN_TOKEN?.trim();
if (!token) {
  console.log('Cloudflare preflight: credenziale esistente assente.');
  process.exit(0);
}

const root = 'https://api.cloudflare.com/client/v4';
async function get(path) {
  const response = await fetch(root + path, {
    headers: { Authorization: 'Bearer ' + token },
    redirect: 'error',
    signal: AbortSignal.timeout(15000),
  });
  const body = await response.json().catch(() => null);
  return { status: response.status, result: body?.success ? body.result : null };
}

let account = process.env.COUNCIL_PLAN_ACCOUNT?.trim();
if (!account) {
  const list = await get('/accounts?per_page=5');
  if (list.result?.length === 1) account = list.result[0].id;
  else {
    console.log('Cloudflare preflight: account non identificabile in sola lettura (HTTP ' + list.status + ').');
    process.exit(0);
  }
}
if (!/^[a-f0-9]{32}$/i.test(account || '')) throw new Error('Identificatore dell’account non valido.');

const subscriptions = await get('/accounts/' + account + '/subscriptions');
if (!Array.isArray(subscriptions.result)) {
  console.log('Cloudflare preflight: abbonamenti non leggibili (HTTP ' + subscriptions.status + ').');
  process.exit(0);
}

const workerPlans = subscriptions.result.flatMap(({ rate_plan, state }) => {
  const plan = rate_plan?.id;
  if (typeof plan !== 'string' || !/workers?/i.test(plan) || !/^[a-z0-9_-]{1,60}$/i.test(plan)) return [];
  return [{ plan, state: /^(active|trialing|pending|canceled|cancelled|expired)$/i.test(state || '') ? state : 'unknown' }];
});
console.log(JSON.stringify({ workerPlans, status: workerPlans.length ? 'review' : 'no_explicit_workers_plan' }));
