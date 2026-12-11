self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 // Only remove cache names owned by this application; do not touch cookies/history.
 for(const name of await caches.keys())if(name.startsWith('council-')||name.startsWith('universal-ai-council-'))await caches.delete(name);
 await self.clients.claim();
})()));
// Network only: no offline cache of HTML or private data.
