"""Bounded parallel discovery across independent providers, never within one provider.

Only metadata requests are concurrent. The caller owns SQLite, image acquisition,
visual analysis, deduplication and permission checks. No extra paid services.
"""
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from urllib.error import HTTPError, URLError
import time

def collect(catalog, genres, sources, limit, adapters, vocabulary, *,
            blocked=(), workers=4, delay=time.sleep, clock=time.monotonic):
    if type(workers) is not int or not 1<=workers<=4:
        raise ValueError("one to four independent metadata workers")
    names=list(dict.fromkeys(sources))
    tasks={name:deque((genre,term) for genre in genres for term in vocabulary[genre])
           for name in names if name not in blocked}
    ready=deque(tasks)
    failures=defaultdict(int)
    errors=[]
    queries=0
    received=0
    started=clock()
    def fetch(name,genre,term,page):
        try:
            return list(adapters[name](term,page,limit)),None
        except (ValueError,KeyError,TypeError,OSError) as exc:
            return [],exc
        finally:
            # Preserve the existing request pacing per provider.
            delay(1)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        running={}
        while ready or running:
            while ready and len(running)<workers:
                name=ready.popleft()
                while tasks[name]:
                    genre,term=tasks[name].popleft()
                    page=catalog.next_page(name,genre,term)
                    if page<=100:
                        future=pool.submit(fetch,name,genre,term,page)
                        running[future]=(name,genre,term,page)
                        queries+=1
                        break
            if not running:
                break
            completed,_=wait(running,return_when=FIRST_COMPLETED)
            # All catalog operations stay on the main thread.
            for future in sorted(completed,key=lambda f:running[f][0]):
                name,genre,term,page=running.pop(future)
                rows,exc=future.result()
                if exc is None:
                    try:
                        for row in rows:
                            row.update(discovery_queries=[{"genre":genre,"term":term}],
                                       analysis_status="NOT_RUN",publication_status="HOLD")
                        catalog.ingest(rows)
                        catalog.advance(name,genre,term,page+1)
                        failures[name]=0
                        received+=len(rows)
                    except (ValueError,KeyError,TypeError,OSError) as err:
                        exc=err
                if exc is not None:
                    failures[name]+=1
                    errors.append({"source":name,"genre":genre,"term":term,"page":page,
                                   "error":str(exc)})
                    limited=isinstance(exc,HTTPError) and exc.code in (403,429)
                    unavailable=isinstance(exc,(TimeoutError,URLError)) and failures[name]>=2
                    if limited or unavailable or failures[name]>=3:
                        errors.append({"source":name,"stage":"cooldown","page":page})
                        tasks[name].clear()
                if tasks[name]:
                    ready.append(name)
    return errors,{"metadata_workers":workers,"metadata_queries":queries,
                   "metadata_rows_received":received,"metadata_elapsed_seconds":round(clock()-started,3)}
