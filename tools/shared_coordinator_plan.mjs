// Offline planning only. Output is a proposal, NOT a committed claim.
import {readFileSync} from 'node:fs';
import {transition} from './shared_coordinator_v1.mjs';
const [stateFile,ledgerFile,requestFile]=process.argv.slice(2);
if(!stateFile||!ledgerFile||!requestFile)throw new Error('usage: node tools/shared_coordinator_plan.mjs STATE LEDGER REQUEST');
const state=JSON.parse(readFileSync(stateFile,'utf8'));
const ledger=readFileSync(ledgerFile,'utf8').trim().split('\n').filter(Boolean).map(JSON.parse);
const req=JSON.parse(readFileSync(requestFile,'utf8'));
console.log(JSON.stringify(transition(state,ledger,req),null,2));
