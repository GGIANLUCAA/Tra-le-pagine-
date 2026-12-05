// Connector-neutral orchestration. Caller supplies an authorized private D1 query/batch adapter.
// No credentials, account IDs, scheduling, or publishing.
import {stable,buildManifest,verifyManifest} from "./zernio_insights_manifest_v2.mjs";

function requireOne(rows,code) {
  if(!Array.isArray(rows)||rows.length!==1) throw Error(code);
  return rows[0];
}
function idString(id) {
  if(!/^\d+$/.test(String(id))||Number(id)<=0) throw Error("INVALID_CAPTURE_ID");
  return String(id);
}
export function scopedSummary(accountId,from,to,page,dashboard,live) {
  if(page.accountId!==accountId||page.success!==true||page.dateRange?.since!==from||page.dateRange?.until!==to||
     dashboard.followers?.byAccount?.length!==1||dashboard.followers.byAccount[0].accountId!==accountId||
     live.pagination?.hasMore!==false||!Array.isArray(live.posts)||!Array.isArray(dashboard.topPosts)) throw Error("SCOPE_HOLD");
  const dates=x=>JSON.stringify([...x].sort());
  // Match timestamps as a conservative scope/coverage check; ambiguous dates HOLD.
  const a=dashboard.topPosts.map(x=>x.publishedAt), b=live.posts.map(x=>x.createdTime);
  if(a.some(x=>typeof x!=="string"||!x)||new Set(a).size!==a.length||dates(a)!==dates(b)) throw Error("INVENTORY_HOLD");
  const posts=dashboard.topPosts.map(x=>({postId:x.postId,publishedAt:x.publishedAt,metrics:x.metrics}));
  if(posts.some(x=>typeof x.postId!=="string"||!x.postId)||new Set(posts.map(x=>x.postId)).size!==posts.length)throw Error("POST_ID_HOLD");
  return {schema:1,source:"Zernio",accountId,dateRange:{from_date:from,to_date:to},dashboardAsOf:dashboard.dataAsOf,pageMetrics:page.metrics,dashboardTotals:dashboard.totals,daily:dashboard.daily,followers:dashboard.followers,posts};
}
export async function beginCapture(db,summary) {
  const r=requireOne(await db.query("INSERT INTO zernio_v2_captures(summary_json) VALUES(?) RETURNING capture_id,started_at",[stable(summary)]),"CAPTURE_CREATE_HOLD");
  return {captureId:idString(r.capture_id),startedAt:r.started_at};
}
async function loadCapture(db,captureId) {
  return requireOne(await db.query("SELECT summary_json,finalized_snapshot_id FROM zernio_v2_captures WHERE capture_id=?",[idString(captureId)]),"CAPTURE_MISSING");
}
export async function stageTimelines(db,captureId,rows) {
  const id=idString(captureId),cap=await loadCapture(db,id),summary=JSON.parse(cap.summary_json);
  if(cap.finalized_snapshot_id!==null)throw Error("CAPTURE_ALREADY_FINAL");
  if(!Array.isArray(rows)||!rows.length||rows.length>9)throw Error("BATCH_SIZE_HOLD");
  const ids=new Set(rows.map(x=>x.postId));
  if(ids.size!==rows.length)throw Error("BATCH_DUPLICATE");
  const subset={...summary,posts:summary.posts.filter(x=>ids.has(x.postId))};
  await buildManifest(subset,rows);
  await db.batch(rows.map(x=>({sql:"INSERT INTO zernio_v2_capture_rows(capture_id,post_id,report_json) SELECT ?,?,? WHERE EXISTS(SELECT 1 FROM zernio_v2_captures WHERE capture_id=? AND finalized_snapshot_id IS NULL) ON CONFLICT(capture_id,post_id) DO NOTHING",params:[id,x.postId,stable(x),id]})));
  const found=await db.query("SELECT post_id,report_json FROM zernio_v2_capture_rows WHERE capture_id=?",[id]);
  const map=new Map(found.map(x=>[x.post_id,stable(JSON.parse(x.report_json))]));
  if(rows.some(x=>map.get(x.postId)!==stable(x)))throw Error("STAGING_READBACK_HOLD");
  return {verified:rows.length,staged:found.length,expected:summary.posts.length};
}
export async function verifySnapshot(db,snapshotId,manifest) {
  const id=idString(snapshotId);
  const stored=requireOne(await db.query("SELECT account_id,report_json FROM zernio_insights_snapshots WHERE snapshot_id=?",[id]),"SNAPSHOT_MISSING");
  if(stored.account_id!==manifest.summary.accountId||stable(JSON.parse(stored.report_json))!==stable(manifest))throw Error("SUMMARY_READBACK_HOLD");
  const rows=await db.query("SELECT post_id,report_json FROM zernio_insights_timelines WHERE snapshot_id=?",[id]);
  const parsed=rows.map(x=>{const t=JSON.parse(x.report_json);if(t.postId!==x.post_id)throw Error("ROW_ID_HOLD");return t;});
  if(!(await verifyManifest(manifest,parsed)))throw Error("MANIFEST_READBACK_HOLD");
  return {snapshotId:id,verified:parsed.length};
}
export async function finalizeCapture(db,captureId) {
  const id=idString(captureId),cap=await loadCapture(db,id),summary=JSON.parse(cap.summary_json);
  const staged=await db.query("SELECT post_id,observed_at,report_json FROM zernio_v2_capture_rows WHERE capture_id=?",[id]);
  const rows=staged.map(x=>{const t=JSON.parse(x.report_json);if(t.postId!==x.post_id)throw Error("STAGED_ID_HOLD");return t;});
  const manifest=await buildManifest(summary,rows),payload=stable(manifest);
  if(cap.finalized_snapshot_id!==null) {
    return {...await verifySnapshot(db,cap.finalized_snapshot_id,manifest),reused:true};
  }
  await db.query("INSERT INTO zernio_insights_snapshots(account_id,dashboard_as_of,report_json) VALUES(?,?,?) ON CONFLICT(account_id,report_json) DO NOTHING",[summary.accountId,summary.dashboardAsOf,payload]);
  const match=requireOne(await db.query("SELECT snapshot_id FROM zernio_insights_snapshots WHERE account_id=? AND report_json=?",[summary.accountId,payload]),"SNAPSHOT_ID_HOLD");
  const sid=idString(match.snapshot_id);
  for(let i=0;i<staged.length;i+=9) {
    await db.batch(staged.slice(i,i+9).map(x=>({sql:"INSERT INTO zernio_insights_timelines(snapshot_id,post_id,observed_at,report_json) VALUES(?,?,?,?) ON CONFLICT(snapshot_id,post_id) DO NOTHING",params:[sid,x.post_id,x.observed_at,x.report_json]})));
  }
  const verified=await verifySnapshot(db,sid,manifest);
  await db.query("UPDATE zernio_v2_captures SET finalized_snapshot_id=? WHERE capture_id=? AND (finalized_snapshot_id IS NULL OR finalized_snapshot_id=?)",[sid,id,sid]);
  if(String((await loadCapture(db,id)).finalized_snapshot_id)!==sid)throw Error("FINALIZATION_HOLD");
  return {...verified,reused:false};
}
