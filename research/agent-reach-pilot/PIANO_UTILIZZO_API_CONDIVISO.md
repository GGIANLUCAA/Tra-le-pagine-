# Piano operativo condiviso — valorizzazione delle API esistenti

Data: 2026-12-06. Stato: PIANO PROPOSTO, non attivazione. Ramo isolato; nessun nuovo cron, acquisto, invio social, modifica di main o chiamata al provider. Obiettivo: un solo comando da ChatGPT Android, riuso di GitHub/Cloudflare e degli adapter esistenti; non un nuovo motore monolitico.

## 1. Inventario e prove
33 nomi di Secrets osservati dall'owner, circa 21 famiglie, non 33 API indipendenti. Alcuni valori possono essere identificatori/alias, non necessariamente chiavi. Mai leggere/stampare valori o riportare saldi privati nei log pubblici. Estendere l'audit esistente src/secret_presence_audit_v1.py e il relativo workflow in un ramo di prova, con mappatura dei nomi effettivi. Una sola scheda per famiglia/provider e account, non una scheda per chiave duplicata. Tenere separati presenza, autenticazione, quota, copertura, licenza, produzione e costo.

| Famiglia | Ruolo | Stato/evidenza disponibile | Prossima azione |
|---|---|---|---|
| LurkAPI | timeline pubbliche miste, date/interazioni | run 47708361697: 5 post, 1 credito; 99 rimasti, daily_top_up=20 | verificare paginazione, testi e altra pagina, dedup ID |
| HasData | profilo/copertina e ricerca post | stesso run: 1 post, 10 crediti; 990/1000; identità pagina confermata | verificare campi profilo e paginazione; bonus solo senza acquisti |
| Apify | metriche pubbliche social mancanti | archive/index 20261130 | cache e query mirate; verificare costo e credito prima di richieste |
| SerpAPI | ricerca Google e Ad Library | run 47644372643: SECRET_MISSING | correggere alias SERPAPI, preflight account gratis |
| Brave Search | ricerca indipendente di fonti | secret visibile, uso live non confermato in questo audit | verificare schema, piano, quota e adapter già presenti |
| Bright Data | estrazione specialistica | index storico; billing HOLD 403 | sospendere nuovi consumi finché billing non verificato |
| Virev | analisi competitor | run 47643886121: auth PASS, saldo insufficiente | nessuna estrazione o ricarica |
| Groq | supervisione e decisioni strutturate | run 47324507467, 47325228270, 47329014152 | riusare adapter WebAction e casi reali, verificare piano |
| Gemini | analisi multimodale, TTS di riserva | integrazione esistente; validità dei singoli token non confermata qui | un test con input pubblico e modello/quota verificati |
| OpenRouter | seconda opinione AI | run 43264951849: 2 chiavi stesso account; 43265754435: output parziale | mantenere allowlist :free e prezzo 0; nessun fallback a pagamento |
| NVIDIA | sperimentazione modelli | audit 20261104, non uso produttivo verificato | identificare credenziale/dev terms; niente inferenza automatica |
| Hugging Face | modelli, embedding, immagini | job condizionali già presenti; quota live da verificare | preferire modelli locali già collaudati; inference solo verificata |
| AI Horde | generazione sperimentale | job manuali già esistenti; riserva non automatica | solo prove esplicitamente richieste; non opere autentiche |
| ElevenLabs | voce approvata Marco Romeo | workflow dedicati; LABAPERTO mappato a ElevenLabs | riusare audio approvato; verifica crediti inclusi prima TTS; niente doppio POST |
| Vidu | clip animate | gateway e controllo saldo esistenti | preventivo, autorizzazione, ledger, QA; niente doppio render |
| Pixabay | media stock | adapter manuale; seconda chiave riserva | query selettive, cache/licenza, no raccolta massiva |
| Browserless | navigazione pubblica autorizzata | bridge sperimentale; alias da controllare | riusare ponte, no login o bypass blocchi |
| Cloudflare | R2, cataloghi, sito | archivi e integrazioni esistenti | riusare asset, checksum, costi e visibilità; no cambi pubblici impliciti |
| Meta | Insights e calendario proprio | gate V3, preflight Meta V3 | mantenere credenziale principale e readback; scritture solo richieste |
| Zernio | alternativa gestione social | integrazione esistente | sola lettura salvo autorizzazione esplicita, evitare duplicati |
| SpeechToText | trascrizione | nome visibile; provider non identificato | identificare senza trasmettere il secret; preferire Whisper locale già presente |

Strumenti senza chiave: Agent Reach solo discovery (Facebook non attribuibile ai concorrenti); Octocrawl nei limiti collaudati; fonti museali e Openverse secondo termini; FFmpeg, OpenCV, PySceneDetect, Whisper, OCR, CLIP e altri moduli già disponibili nei rispettivi rami. Non duplicare motori.

## 2. Scelta operativa per compito
- VisioneVideo: prima indici e benchmark esistenti; LurkAPI per post/date/formati/interazioni; HasData solo per campi profilo mancanti; Apify per visualizzazioni o altre lacune con budget verificato; SerpAPI/Brave per tracce esterne/Ad Library; Meta per Insights propri. Confronti per età/formato; distinguere traffico ignoto e pubblicità verificata. Non inferire metriche private dei concorrenti.
- ArtDiscovery: fonti museali aperte e archivio prima; Brave/SerpAPI e Agent Reach per discovery aggiuntiva; Hugging Face/CLIP e hash per selezione/dedup; Cloudflare per asset approvati. Nessuna generazione sostitutiva per opere autentiche.
- ArtVision: dossier fonti; Gemini/Groq/OpenRouter solo per compiti specifici quando quota e diritti consentono; voce approvata esistente/ElevenLabs; Whisper, PySceneDetect, FFmpeg e OCR per QA. Vidu soltanto se previsto dal format e autorizzato; no nuove generazioni per un test tecnico.
- ArtMotion: fonte originale, dedup, controllo preventivo, Vidu con gate; controlli locali su mani/oggetti/frame/audio e giudizio editoriale separato.
- API Discovery / lavoro generale: usare catalogo esistente, Brave/SerpAPI/GitHub/Agent Reach/Octocrawl per trovare e verificare fonti, senza usare crediti per duplicati. Groq supervisore di azioni consentite, non esecutore arbitrario.

## 3. Regole di instradamento e budget (proposta)
1. Leggere AGENTS.md, START_HERE_GPT.md, docs/REGOLE_ATTIVE.md e handoff del progetto. L'inventario non modifica permessi.
2. Identificare risultato concreto e campo mancante. Consultare cache, archivi e precedenti prove prima di chiamare API. Se il dato stabile esiste, riusarlo.
3. Scegliere una fonte primaria sulla base di copertura, affidabilità, latenza e costo per risultato utile. Non chiamare tutte le API per ogni compito. Seconda fonte soltanto per lacuna o riscontro motivato.
4. Preflight: credenziale, endpoint ufficiale, termini, licenza, costo, quota residua e scadenza. Nessun servizio con prezzo/piano ignoto, nessuna ricarica. Mantiene config/free_llm_zero_cost_v1.json default_deny=true finché singola route non è verificata/autorizzata. I crediti inclusi dei servizi già pagati sono consumabili soltanto nei limiti di autorizzazioni specifiche; niente acquisti.
5. Budget pilota proposto: LurkAPI <=5 crediti per sessione e <=10 al giorno, riserva 20 crediti; se saldo o costo non verificato HOLD. HasData <=20 crediti per sessione, riserva 200 crediti; se saldo insufficiente HOLD. Questi sono tetti interni, non autorizzazione a spendere o promessa di recupero. Correggere la gate originaria quando i bonus gratuiti aumentano il totale solo dopo verifica documentata del piano. Le altre API: massimo 1-3 richieste iniziali dopo verifica dei limiti e costo per azione. Non consumare crediti per il solo fatto che scadono. Niente retry su 401/403/429, verifica anti-bot o limite; stop e registrare. Non usare chiavi multiple, proxy o account per eludere quote, restrizioni o condizioni.
6. Registrare per chiamata: provider, funzione, run, data, costo unitario e debitato, quota disponibile (solo ove pubblicabile), record unici, campi validi/mancanti, fonte, dedup, esito e motivazione. Niente credenziali, cookie, contatti o payload privati nel repo pubblico. Dati propri riservati in archivi privati già autorizzati.
7. Riutilizzare risultati verificati; nessuna decisione editoriale automatica da un campione piccolo, nessuna promessa di crescita. Conservare gate social, audio, diritti, QA e autorizzazione owner.

## 4. Fasi di attuazione, non scadenze promesse
A — Inventario: aggiornare audit presenza con i 33 nomi verificati dall'owner; solo booleani. Correggere alias SerpAPI e verificare Browserless, Brave, OpenRouter, credenziali di riserva. Identificare SpeechToText senza inviare token a host ignoti. Distinguere storico e attuale.
B — Collaudi prioritari: SerpAPI account + una ricerca se free verificato; Brave quota/piano + una ricerca se verificato; LurkAPI paginazione di due pagine pubbliche autorizzate al test, massimo 5 crediti; HasData confronto profilo e paginazione entro 20 crediti. Nessun nuovo test Virev/Bright Data prima dello sblocco economico. Controllare effettivi debiti.
C — Riutilizzo AI: un confronto su stesso dossier pubblico con Gemini/Groq/OpenRouter soltanto su route autorizzate; confrontare completezza, accuratezza, JSON, costo e latenza. Niente nuovo framework o abbonamento. NVIDIA/HF dopo quota, licenza e beneficio concreto.
D — Verifica operativa: tre incarichi reali (ricerca competitor 360°, nuove opere autentiche, QA video già disponibile). Confrontare con percorso attuale, misurare risultati unici, tempo, errori e consumo. Conservare solo adapter che migliorano il lavoro; nessuna produzione o pubblicazione implicita.
E — Condivisione: aggiornare gli handoff esistenti con link all'inventario consolidato e alle prove; eventuale integrazione main solo dopo review. Niente nuovo task ricorrente. Usare cicli esistenti soltanto se coerente con incarico/permessi e con policy costi.

## 5. Criteri di completamento
- 33/33 voci inventariate: uso, alias, stato, evidenza, ultima verifica, quota/account (non valori segreti), costo, permessi, priorità.
- 100% chiamate autorizzate con registrazione e gate economico; niente spesa aggiuntiva.
- Ciascuna API classificata operativa / parziale / riserva / HOLD / dismessa, con prova reale o motivo; nessuna falsa certificazione.
- Almeno un risultato verificato per ogni API che si propone di usare in produzione; confronto con alternative esistenti e gestione errori.
- Tre prove end-to-end con output recuperabile da Android e memoria condivisa consultabile. Niente nuova manutenzione non necessaria.

## Evidenze da riusare
- docs/API_SECRETS_AUDIT_20261104.md
- docs/G0DM0D3_FREE_MULTIAI_PILOT_20261112.md
- docs/WEBACTION_GROQ_VERIFIED_20261204.md
- docs/ARTVISION_BROWSERLESS_BRIDGE_V1_20261115.md
- research/agent-reach-pilot/provider-evidence-20261206.json
- research/agent-reach-pilot/targeted-evidence-20261206.json
- branch research/socialgrowth-20261206: research/visionevideo-social-research-index-v1.json
- run 47644372643 (SerpAPI), 47643886121 (Virev), 47708361697 (HasData/LurkAPI)
Non dichiarare che tutte le API siano valide: i risultati sono storici e selettivi.

## Direttiva trasversale ChatGPT (owner, 06/12/2026)
Riferimento unico: [Uso API in tutte le conversazioni](../../docs/GPT_API_GLOBAL_ACCESS.md). Applicabile anche a incarichi estranei ai progetti artistici, quando pertinente e autorizzato. Nessuna estensione implicita di permessi, spesa o attivazione.
