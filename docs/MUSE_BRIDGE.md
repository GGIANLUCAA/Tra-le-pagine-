# Muse Bridge V1 — pilot, 8 dicembre 2026

Stato aggiornato 10/12/2026: pilot main collaudato in sola lettura; ricevute queue/muse_receipts/gpt-muse-pilot-ping-20261208-001.json e queue/muse_receipts/muse-meta-auth-20261209-001.json OK, zero scritture esterne. Non prova capacità di pubblicazione né validità attuale delle credenziali. Memoria condivisa: docs/SHARED_MEMORY.md e queue/shared_state/current.json. Fonte: istruzioni Muse 2026-12-08. Leggere AGENTS.md e docs/REGOLE_ATTIVE.md. Nessuna pubblicazione, spesa, cancellazione, nuova pianificazione o esportazione di dati privati autorizzata.

## Contratto operativo
Muse committa su main, dopo integrazione del workflow, queue/muse_requests/current.json:
```json
{"request_id":"muse-pilot-001","operation":"bridge_ping","dry_run":true,"approved_by_gianluca":false,"approval_reference":"","params":{}}
```
Operazioni abilitate nel pilot: bridge_ping (nessuna API) e meta_auth_check (riuso di tools/meta_page_auth_v3.py a revisione fissata, sola lettura). Sostituire l'ID con un ID univoco a ogni richiesta; una richiesta alla volta, attendere la ricevuta queue/muse_receipts/<request_id>.json. Una ricevuta OK di bridge_ping prova il trasporto, non prova alcuna API. Una ricevuta OK di meta_auth_check prova solo autenticazione Meta, non insights né pubblicazione. Non inviare più richieste concorrenti sul file current.json: Actions può sostituire i run pending. Il push delle ricevute può fallire se main avanza; non rilanciare automaticamente una scrittura esterna.

Repository pubblico: ricevute con soli stato, operazione, ID richiesta e run; vietati metriche private, URL firmati, token, dati di account o corpi API. Segreti confinati nel job specifico, codice autenticazione fissato al commit 07d2065c9f38c5c81735dda49706a5e1b803af9c. Nessuna shell controllabile dalla richiesta. I flag approvazione nel JSON sono dichiarazioni, non autorizzazione verificabile: future operazioni con effetti esterni richiedono gate owner indipendente, con richiesta/parametri/hash specifici e protezione del codice eseguibile; vietato abilitare tutte le chiavi in un job generico.

## Inventario iniziale verificato su main (non esaustivo)
A = trigger push già presente, soggetto a vincoli e a regole owner. B = candidato adattatore, non abilitato. C = HOLD / non verificato.

| Capacità | Workflow/script reale | Nomi Secrets, non valori | Trigger osservato | Classe / accesso Muse |
|---|---|---|---|---|
| Meta autenticazione/calendario | .github/workflows/meta-page-readonly-preflight.yml; tools/meta_page_auth_v3.py | META_USER_ACCESS_TOKEN2, META_GRAPH_API_VERSION (fallback); vars META_PAGE_ID, META_GRAPH_API_VERSION | dispatch, cron esistente, push al workflow | B, meta_auth_check nel pilot; calendario ancora HOLD |
| Meta insights | .github/workflows/meta-reels-v3-insights.yml; tools/meta_reels_insights_v3.py | META_USER_ACCESS_TOKEN2, REELS_D1_API_TOKEN, META_GRAPH_API_VERSION | push su tools/meta_reels_insights_v3.py e workflow, dispatch, cron | A tecnico; non modificare codice per innescare; dati privati D1, adattatore dedicato futuro |
| Riparazione cover precedente | .github/workflows/meta-existing-cover-repair-v2.yml | META_USER_ACCESS_TOKEN2, CLOUDFLARE_API_TOKEN, ARTVISION_R2_READ_CREDENTIALS | solo dispatch | C: target storico fisso, non rieseguire; nuovo script importato nel ramo |
| Nuova cover lock v1 | tools/meta_set_video_cover_v1.py (importato da commit Muse a577992133e80006a87254e11aba041fb21698d4) | META_USER_ACCESS_TOKEN2, vars META_PAGE_ID e META_GRAPH_API_VERSION | nessun trigger attivo | B: HOLD asset Bruegel e gate indipendente, verifica ID pubblicato |
| TTS ElevenLabs / quota | .github/workflows/artvision-v344-credits-readonly.yml | ELEVENLABS_API_KEY | push ramo feature/artvision-cot-storm-social-directors-cut-v344 su queue/TRIGGER_COT_V344_CREDIT_READONLY.txt con messaggio V344_CREDITS_GET_ONLY | A tecnico storico; non riattivare automaticamente; nuovo adattatore B |
| Groq | .github/workflows/groq-editorial-v1.yml; src/groq_editorial_v1.py | GROQ_API_KEY, GROQ | push/PR test offline; dispatch presenza chiave | B: nessuna inferenza autorizzata |
| Audit API AI/fonti | .github/workflows/api-live-readonly-test-v1.yml; src/api_live_readonly_diagnostic_v1.py | NVIDIA_API_KEY, NVIDIA, NVIDIA_NIM_API_KEY, NVIDIA_KEY, NVIDIA_NIM, NGC_API_KEY, INVIDIA, INVIDIA_API_KEY, GROQ_API_KEY, GROQ, GEMINI_API_KEY, HF_TOKEN, HUGGINGFACE_TOKEN, OPENROUTER_API_KEY, OPENROUTER2, PIXABAY, PIXABAY_API_KEY, AIHORDE_API_KEY, VIDUOK, VIDU_API_KEY | dispatch live; PR offline | B: verificare singolo probe e quota prima di collegarlo |
| Fonti immagini | .github/workflows/fonti-immagini-gratuite-v1.yml; src/free_sources_bridge_v1.py | PIXABAY, PIXABAY_API_KEY, PRIXIBAY2, AIHORDE_API_KEY, AIHORDE_API_KEY_2, GEMINI_API_KEY, OPENROUTER2, OPENROUTER_API_KEY, PEXELS_API_KEY | dispatch status/plan/pixabay/openverse; push ramo specifico e PR | B |
| Instagram, Meta prescan/schedule/publish, TTS Gemini, R2 staging, render queue | inventario da completare su workflow e script reali | non dedurre nomi | non verificato | C/HOLD fino a verifica |

Le fonti pubbliche senza chiave già dichiarate operative da Muse nel PDF (Met, Cleveland, Wikimedia, Openverse, Internet Archive e cataloghi) non richiedono un ponte.

## Copertina Bruegel
Asset atteso assets/covers/bruegel-fall-of-the-rebel-angels.jpg, JPEG 1080x1920, SHA256 cd67c666fc488913059f5026c97e843369388576a2fd927f2846798339883267. Non presente su main al controllo; recuperare template-bruegel.jpg originale o storage già autorizzato. Mai inventare asset o ID. Dry-run copertina soltanto dopo pubblicazione prevista 9 dicembre 2026 09:00 Europe/Rome, con ID nativi verificati. Non usare il workflow appendice originale con apply controllato solo da JSON; serve workflow limitato e gate owner indipendente per scritture.

## Test da completare
1. Integrare pilot dopo revisione workflow e protezione branch/percorsi.
2. Commit request bridge_ping, leggere ricevuta e run.
3. Commit meta_auth_check con ID diverso, leggere ricevuta e run.
4. Verificare rifiuto offline di operazioni non allowlisted e apply.
5. Completare inventario, collegare adapter specifici e verificare ogni operazione, senza duplicare implementazioni.
6. Nessuna dichiarazione di autonomia 100% finché i test non sono riusciti.
