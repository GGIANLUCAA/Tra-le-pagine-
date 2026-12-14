#!/usr/bin/env node
// Optional read-only balance probe. Does not call a model or log a credential.
// Supply DEEPSEEK_API_KEY through the local process environment, never command arguments.
const key = process.env.DEEPSEEK_API_KEY?.trim();
if (!key) { console.error("HOLD: configure DEEPSEEK_API_KEY privately"); process.exit(2); }
try {
  const r = await fetch("https://api.deepseek.com/user/balance", {
    method: "GET", headers: { Authorization: "Bearer " + key, Accept: "application/json" },
    redirect: "error", signal: AbortSignal.timeout(15000)
  });
  if (!r.ok) { console.error("Balance request failed: HTTP " + r.status); process.exitCode = 1; }
  else {
    const d = await r.json();
    if (typeof d.is_available !== "boolean" || !Array.isArray(d.balance_infos)) throw Error("Unexpected schema");
    const balances = d.balance_infos.map(x => {
      if (!/^[A-Z]{3}$/.test(x.currency) || !["total_balance","granted_balance","topped_up_balance"].every(k => typeof x[k] === "string" && /^\d+(\.\d+)?$/.test(x[k]))) throw Error("Unexpected balance format");
      return { currency:x.currency, total_balance:x.total_balance, granted_balance:x.granted_balance, topped_up_balance:x.topped_up_balance };
    });
    console.log(JSON.stringify({ is_available:d.is_available, balances, inference_performed:false },null,2));
  }
} catch { console.error("Balance unavailable; no model requests sent."); process.exitCode = 1; }
