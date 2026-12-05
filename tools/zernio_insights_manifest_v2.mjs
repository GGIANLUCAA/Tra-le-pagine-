// Private observation identity; no credentials, provider data or network calls.
export function canonical(value) {
  if (value === null || typeof value === "boolean" || typeof value === "string") return value;
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (Array.isArray(value)) return value.map(canonical);
  if (value && typeof value === "object" && (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null)) {
    return Object.fromEntries(Object.keys(value).sort().map(k => [k, canonical(value[k])]));
  }
  throw new Error("INVALID_JSON_VALUE");
}
export const stable = value => JSON.stringify(canonical(value));
export async function digest(value) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(stable(value)));
  return Array.from(new Uint8Array(b), x => x.toString(16).padStart(2, "0")).join("");
}
export async function buildManifest(summary, timelines) {
  if (summary.schema !== 1 || summary.source !== "Zernio" || typeof summary.accountId !== "string" || !summary.accountId || !Array.isArray(summary.posts)) throw new Error("INVALID_SUMMARY");
  const {from_date, to_date} = summary.dateRange || {};
  const dateOK = d => typeof d === "string" && /^\d{4}-\d{2}-\d{2}$/.test(d);
  if (!dateOK(from_date) || !dateOK(to_date) || from_date > to_date) throw new Error("INVALID_WINDOW");
  const ids = summary.posts.map(p => p.postId);
  if (ids.some(x => typeof x !== "string" || !x) || new Set(ids).size !== ids.length) throw new Error("DUPLICATE_OR_INVALID_POST");
  if (!Array.isArray(timelines) || timelines.length !== ids.length) throw new Error("INCOMPLETE_TIMELINES");
  const found = new Map();
  for (const t of timelines) {
    if (!ids.includes(t.postId) || found.has(t.postId) || !Array.isArray(t.timeline)) throw new Error("TIMELINE_ID_OR_SHAPE");
    const seen = new Set();
    for (const row of t.timeline) {
      if (!dateOK(row.date) || row.date < from_date || row.date > to_date || row.platform !== "facebook" || typeof row.platformPostId !== "string" || !row.platformPostId) throw new Error("TIMELINE_SCOPE");
      const key = row.date + ":" + row.platformPostId;
      if (seen.has(key)) throw new Error("DUPLICATE_TIMELINE_DAY");
      seen.add(key);
    }
    const identity = new Set(t.timeline.map(row => row.platformPostId));
    if (identity.size > 1) throw new Error("MULTIPLE_NATIVE_POSTS");
    found.set(t.postId, await digest(t));
  }
  const normalized = {...summary, posts: [...summary.posts].sort((a,b)=>a.postId.localeCompare(b.postId))};
  return canonical({schema:2,source:"Zernio",summary:normalized,coverage:{expected:ids.length,received:found.size,complete:true},timelineManifest:[...found].sort(([a],[b])=>a.localeCompare(b)).map(([postId,sha256])=>({postId,sha256}))});
}
export async function verifyManifest(manifest, timelines) {
  return stable(manifest) === stable(await buildManifest(manifest.summary, timelines));
}
