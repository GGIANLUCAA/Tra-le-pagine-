import { deepEqual, equal, throws } from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {projectActivities} from './shared_activity_v1.mjs';
const events=[
  {
    "v": 1,
    "event_id": "demo-document-01",
    "item_id": "demo-document",
    "project": "demo-office",
    "kind": "task",
    "title": "Preparare documento immaginario",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 1,
    "previous": null,
    "status": "proposed",
    "scheduled_at": null
  },
  {
    "v": 1,
    "event_id": "demo-document-02",
    "item_id": "demo-document",
    "project": "demo-office",
    "kind": "task",
    "title": "Preparare documento immaginario",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 2,
    "previous": "demo-document-01",
    "status": "planned",
    "scheduled_at": "2026-12-12T10:00:00+01:00"
  },
  {
    "v": 1,
    "event_id": "demo-garage-01",
    "item_id": "demo-garage",
    "project": "demo-commerce",
    "kind": "appointment",
    "title": "Appuntamento veicolo immaginario",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 1,
    "previous": null,
    "status": "proposed",
    "scheduled_at": null
  },
  {
    "v": 1,
    "event_id": "demo-garage-02",
    "item_id": "demo-garage",
    "project": "demo-commerce",
    "kind": "appointment",
    "title": "Appuntamento veicolo immaginario",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 2,
    "previous": "demo-garage-01",
    "status": "planned",
    "scheduled_at": "2026-12-12T14:00:00+01:00"
  },
  {
    "v": 1,
    "event_id": "demo-post-01",
    "item_id": "demo-post",
    "project": "demo-media",
    "kind": "publication",
    "title": "Proposta post fittizio",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 1,
    "previous": null,
    "status": "proposed",
    "scheduled_at": null
  },
  {
    "v": 1,
    "event_id": "demo-post-02",
    "item_id": "demo-post",
    "project": "demo-media",
    "kind": "publication",
    "title": "Proposta post fittizio",
    "actor": "GPT",
    "at": "2026-12-11T00:12:00+01:00",
    "classification": "synthetic_public",
    "revision": 2,
    "previous": "demo-post-01",
    "status": "planned",
    "scheduled_at": "2026-12-13T09:00:00+01:00"
  }
];
function activityTests(){
 let n=0;const ok=x=>{if(!x)throw Error("activity assertion "+(n+1));n++};const reject=f=>{let b=false;try{f()}catch{b=true}ok(b)};
 const p=projectActivities(events);ok(p.activities.length===3);ok(p.calendar.length===3);ok(p.external_verified_count===0);ok(p.calendar[0].item_id==="demo-document");ok(p.calendar[2].status==="planned");
 reject(()=>projectActivities([...events,events[0]]));reject(()=>projectActivities(events.slice(1)));reject(()=>projectActivities([{...events[0],classification:"private"}]));reject(()=>projectActivities([{...events[0],status:"planned"}]));reject(()=>projectActivities([events[0],{...events[1],scheduled_at:null}]));reject(()=>projectActivities([events[0],{...events[1],revision:3}]));reject(()=>projectActivities([events[0],{...events[1],previous:"wrong-id"}]));reject(()=>projectActivities([events[0],{...events[1],project:"different-project"}]));reject(()=>projectActivities([events[0],{...events[1],actor:"other"}]));
 const last=events[1],cancel={...last,event_id:"demo-document-03",revision:3,previous:last.event_id,status:"cancelled"};
 ok(projectActivities([...events,cancel]).calendar.length===2);reject(()=>projectActivities([...events,cancel,{...cancel,event_id:"demo-document-04",revision:4,previous:cancel.event_id,status:"planned"}]));
 const pub=events[5];reject(()=>projectActivities([...events,{...pub,event_id:"demo-post-03",revision:3,previous:pub.event_id,status:"completed"}]));
 return n;
}
console.log('PASS assertions:',activityTests());

const read = name => JSON.parse(readFileSync(new URL('../communication/activity/' + name, import.meta.url), 'utf8'));
const history = read('events.json');
const projection = projectActivities(history);
deepEqual(projection, read('projection.json'));
deepEqual(history.slice(0, events.length), events);

const endOfPilot = history.findIndex(event => event.event_id === 'demo-lab-03');
const pilot = projectActivities(history.slice(0, endOfPilot + 1));
equal(endOfPilot + 1, 14);
deepEqual(pilot.calendar.map(({ item_id, scheduled_at }) => [item_id, scheduled_at]), [
  ['demo-document', '2026-12-12T10:00:00+01:00'],
  ['demo-garage', '2026-12-12T16:30:00+01:00'],
  ['demo-museum', '2026-12-13T11:15:00+01:00']
]);
deepEqual(pilot.activities.filter(event => event.status === 'cancelled').map(event => event.item_id), [
  'demo-lab', 'demo-post'
]);
equal(pilot.external_verified_count, 0);

const garage = history.find(event => event.event_id === 'demo-garage-03');
const stale = { ...garage, event_id: 'demo-garage-conflicting-write', actor: 'GPT' };
const garagePrefix = history.slice(0, history.indexOf(garage));
equal(projectActivities([...garagePrefix, stale]).calendar.find(e => e.item_id === 'demo-garage').source_event, stale.event_id);
throws(() => projectActivities([...garagePrefix, garage, stale]), /invalid transition/);
throws(() => projectActivities([...garagePrefix, stale, garage]), /invalid transition/);
const offset = { ...garage, scheduled_at: '2026-12-12T09:30:00Z' };
deepEqual(projectActivities([...garagePrefix, offset]).calendar.map(event => event.item_id),
  ['demo-document', 'demo-garage', 'demo-post']);
console.log('PASS calendar readback: 14 pilot events, 2 moves, 2 cancellations, revision conflicts and offset ordering');
