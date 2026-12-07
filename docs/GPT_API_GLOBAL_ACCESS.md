# Direttiva dell'owner — uso trasversale delle API disponibili

Data: 2026-12-06. Ambito richiesto dall'owner: tutte le proprie conversazioni ChatGPT, comprese quelle estranee ai progetti artistici. Preferenza permanente: considerare le risorse già disponibili quando utili per un incarico, senza obbligare l'utente a ripetere l'inventario o a cambiare app. Questo documento è un riferimento condiviso, NON una modifica delle impostazioni account ChatGPT, NON un'autorizzazione generale di spesa o scrittura, NON un nuovo runtime. È consultabile da altre sessioni che dispongono di accesso al repository. Le regole di sicurezza, accesso, costi e del progetto specifico restano prevalenti.

## Punto d'ingresso unico
Repository: GGIANLUCAA/Tra-le-pagine-
Ramo: research/agent-reach-pilot-20261206
Piano e inventario: research/agent-reach-pilot/PIANO_UTILIZZO_API_CONDIVISO.md
Prima di pianificare una nuova integrazione, consultare questi riferimenti, le prove e le regole del progetto eventualmente coinvolto. Usare il connettore GitHub disponibile, non chiedere le chiavi. Se la sessione non può accedere a GitHub o ai runner, dichiararlo; non fingere esecuzioni o accesso ai Secrets.

## Mappa di scelta trasversale
- Ricerca Internet e fonti: Brave Search, SerpAPI (quota/piano e alias da verificare), Agent Reach, GitHub, Octocrawl; ricerca nativa ChatGPT quando sufficiente.
- Social e marketing: LurkAPI per timeline pubbliche miste, HasData per profilo/copertina, Apify per campi mancanti; Meta e Zernio per account propri autorizzati. Virev in HOLD per saldo insufficiente; Bright Data in HOLD per fatturazione non verificata.
- Analisi AI: Groq per decisioni strutturate; Gemini per analisi multimodale; OpenRouter solo route :free verificate; NVIDIA e Hugging Face solo con quota, termini e licenza compatibili. Non inviare dati privati a modelli esterni senza autorizzazione appropriata.
- Media: ElevenLabs per voci autorizzate; Vidu per animazione con gate; Pixabay per ricerca selettiva e licenze; AI Horde per esperimenti sintetici, non opere autentiche; Whisper/FFmpeg/OpenCV/PySceneDetect/OCR locali quando sufficienti. SpeechToText: provider da identificare, non usare un token sconosciuto.
- Navigazione e archivi: Browserless soltanto per usi approvati, Cloudflare per archivi e asset autorizzati; niente pubblicazione o esposizione di dati privati implicita.

33 voci di Secrets erano visibili nello screenshot dell'owner, circa 21 famiglie di servizi. Non equivale a 33 API indipendenti né a 33 credenziali valide. I nomi operativi già verificati e gli alias da correggere sono descritti nel piano e nei workflow; non duplicare le credenziali. HasData/LurkAPI collaudati il 6 dicembre, Groq e OpenRouter con evidenze precedenti; stato, quota e condizioni devono essere ricontrollati per l'uso effettivo.

## Regola operativa per ogni chat
1. Identificare il risultato richiesto; scegliere lo strumento che aggiunge valore concreto. Non attivare tutte le API indiscriminatamente.
2. Consultare dati, cache e strumenti già disponibili. Se il lavoro è eseguibile senza API, preferire il percorso più semplice. Se utile, usare le integrazioni esistenti direttamente e completare i passaggi consentiti senza richiedere ripetute conferme ordinarie.
3. Prima della chiamata verificare quota, costo effettivo, termini, licenza, endpoint, autorizzazioni e pertinenza. Gratuità o crediti inclusi non sono presunti. Nessun acquisto, abbonamento nuovo, ricarica, consumo non autorizzato o aggiramento delle quote con chiavi duplicate. Nessun login remoto nuovo, pubblicazione, modifica di account, produzione onerosa o nuovo cron implicito.
4. Le chiavi restano nei GitHub Actions Secrets. Mai copiarle in chat, codice, file pubblici, report o prompt. Usare solo i workflow isolati e approvati per il servizio interessato, con minimo privilegio. Proteggere dati personali, documenti e risultati privati. La presenza di una chiave non autorizza ogni uso.
5. Fermarsi davanti a blocchi di accesso, quote, errori di autenticazione o vincoli economici. Cambiare strategia con fonti lecite alternative, senza eludere restrizioni. Non ripetere richieste già riuscite o pagate.
6. Registrare risultati riutilizzabili, fonte, data, limiti, costo e prova; separare dati osservati da inferenze. Scrivere solo informazioni pubblicabili nel repository pubblico, dati riservati in archivi privati autorizzati. Non dichiarare verifiche mai eseguite.

## Testo breve per le istruzioni personalizzate ChatGPT
Considera in tutte le mie conversazioni, anche fuori dai progetti, le API e gli strumenti che possiedo già. Quando utili, consulta il mio inventario GitHub GGIANLUCAA/Tra-le-pagine-, ramo research/agent-reach-pilot-20261206, file docs/GPT_API_GLOBAL_ACCESS.md e relativo piano. Sfrutta autonomamente le integrazioni esistenti e le quote gratuite verificate, riusa risultati e memoria condivisa, scegli gli strumenti più efficaci senza costruire sistemi inutili. Le chiavi rimangono nei GitHub Secrets: non chiederle in chat. Non sostenere nuovi costi, non aggirare limiti, non effettuare scritture, pubblicazioni o azioni esterne non autorizzate. Se uno strumento non funziona, cambia strategia e indica i limiti reali. Se non hai accesso alle integrazioni in una chat, dichiaralo.

## Evidenze e limiti
- Piano operativo: research/agent-reach-pilot/PIANO_UTILIZZO_API_CONDIVISO.md
- HasData/LurkAPI: research/agent-reach-pilot/provider-evidence-20261206.json
- Agent Reach: research/agent-reach-pilot/targeted-evidence-20261206.json
- Groq: docs/WEBACTION_GROQ_VERIFIED_20261204.md
- OpenRouter: docs/G0DM0D3_FREE_MULTIAI_PILOT_20261112.md
Questa direttiva non garantisce memoria globale, accesso alle credenziali o disponibilità dei connettori in tutte le conversazioni. L'owner può inserire il testo breve nelle istruzioni personalizzate o aggiornare la sintesi della memoria dalle impostazioni. Nessun nuovo workflow, cron, costo o modifica a main è effettuato da questo salvataggio.

## Inventario verificato (06/12/2026)
Run 47715827844: 33/33 voci rilevate, 59 alias controllati, 6 test offline superati, zero chiamate ai provider. Evidenza: research/agent-reach-pilot/secret-presence-evidence-20261206.json. È una prova di presenza, non validità/quota. Per SerpAPI il nome effettivo è SERPAPI; avviato un test isolato con controllo piano free e riserva, massimo una ricerca pubblica, nessuna ricarica. Non modifica il workflow socialgrowth attivo.

## SerpAPI e prossimo controllo (07/12/2026, Europe/Rome)
SerpAPI: run 47715926602 PASS, piano gratuito confermato, 5 risultati pertinenti, debito osservato 0 (possibile cache), nessun acquisto. Evidenza: research/agent-reach-pilot/serpapi-free-evidence-20261206.json. Brave Search: HOLD piano/credito non verificati; la documentazione richiede una chiave admin separata per la lettura delle statistiche di consumo (https://api-dashboard.search.brave.com/documentation/guides/admin-api). Non chiamare la ricerca con la sola presenza del token. Verifica dashboard e tetto di spesa prima dell'uso. OpenRouter: controllo GET chiave esistente e catalogo modelli gratuiti; nessuna inferenza né modifica di config. Riferimento: https://openrouter.ai/docs/api/api-reference/api-keys/get-current-api-key .

## OpenRouter: catalogo e quota (07/12/2026, Europe/Rome)
Run 47718327521: HTTP 200 chiave OPENRUTER3, piano free, quota giornaliera disponibile, 12 modelli testuali :free con prezzi verificati a zero nel catalogo. Zero inferenze, zero acquisti. Evidenza: research/agent-reach-pilot/openrouter-quota-evidence-20261207.json. Nessuna route attivata automaticamente. La qualità e raggiungibilità dei modelli richiedono un test separato e verifica quota/prezzi attuali. Non alternare OPENRUTER2/3 per aggirare limiti condivisi. Brave resta HOLD per fatturazione non verificata.

## OpenRouter: esito prova analitica e prossimi controlli (07/12/2026)
Run 47852474372: HOLD_PRICE_OR_MODEL, autenticazione 200, piano free e riserva disponibili, catalogo 200; il gate più restrittivo sul modello non è passato. Nessun POST, nessuna inferenza, nessun acquisto. Non implica prezzo positivo: manca la conferma completa. Evidenza: research/agent-reach-pilot/openrouter-public-pilot-evidence-20261207.json. Nessuna route produttiva attivata. Avviati controlli GET di sola lettura per Gemini (catalogo) e Hugging Face (autenticazione), senza stampa del profilo o inferenza. Documentazione: https://ai.google.dev/api/models ; https://huggingface.co/docs/hub/oauth . Quota e fatturazione rimangono da verificare separatamente.
