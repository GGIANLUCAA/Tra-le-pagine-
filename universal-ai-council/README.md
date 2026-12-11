# Universal AI Council

## 11. Android Only

L’intero flusso si gestisce da Android. Chrome apre e installa la PWA. GitHub web e Codex gestiscono codice e revisioni, GitHub Actions esegue build, test e deploy, Cloudflare esegue le discussioni, conserva lo storico e custodisce i segreti. Tutti i comandi dei workflow vengono eseguiti dai runner cloud.

Il Council avvia almeno 2 modelli nello stesso turno, fino all'intero catalogo in gruppi di massimo cinque e salva ciascuna risposta appena arriva. Dopo le risposte produce una sintesi. La PWA aggiorna lo stato durante il turno. **Continua** confronta i risultati precedenti tra i modelli, **Approfondisci** indaga i punti aperti, **Correggi** può sostituire il turno attivo con uno aggiornato, **Interrompi** annulla il turno e **Ripeti** crea una nuova discussione con la domanda originale. Lo storico resta disponibile dopo la chiusura dell’app. La PWA consente download Markdown e condivisione Android. L’archivio ha paginazione. Ogni discussione può contenere fino a 12 turni.

## Uso quotidiano da Android

All’accesso, **Resta connesso su questo dispositivo** conserva la sessione per 30 giorni. Apri il Council, scrivi una domanda e tocca **Avvia confronto**. Il Council propone DeepSeek V4.1 Flash, Apertus 8B e GPT-OSS 20B, su due servizi indipendenti. La selezione consigliata esclude i modelli sperimentali, quando sono disponibili almeno due modelli ordinari. Tocca **Modifica** per scegliere altri modelli o consultare la quota. **Seleziona tutti** include l’intero catalogo nello stesso confronto. Per limitare i picchi, il Worker invia gruppi fino a cinque richieste in parallelo, con al massimo due per servizio, e mostra ogni risposta appena arriva. **Selezione consigliata** ripristina tre opzioni disponibili. La barra in basso porta a **Nuova**, **Ultima** e **Storico**. Durante il confronto trovi **Continua** o **Interrompi** in basso e gli altri comandi in **Azioni**. Tocca una scheda per leggere la risposta del singolo modello. Da **Menu → Installa app** puoi aggiungere il Council alla schermata Home.

## Attivazione da Android

1. Nel pannello Cloudflare **Workers & Pages**, verifica che l’account destinato al Council sia sul piano **Workers Free** e abbia il sottodominio workers.dev attivo. Il deploy usa un Worker dedicato con un Durable Object SQLite. Usa un account Free per evitare addebiti anche con il crescere dello storico.
2. In GitHub, apri **Settings → Secrets and variables → Actions**. Imposta la variabile `COUNCIL_FREE_ACCOUNT_ID` con l’ID dell’account verificato e il secret `COUNCIL_CLOUDFLARE_API_TOKEN` con un token già disponibile, limitato a **Workers Scripts: Edit** per quell’account. Gestisci i segreti nei pannelli dei servizi. Il repository è pubblico.
3. Quando il workflow è su `main`, apri **Actions → Universal AI Council → Run workflow** e seleziona l’opzione deploy. Usa l’URL riportato dal job. Senza l’opzione selezionata vengono eseguiti solo i test. Da GitHub web puoi rilanciare il job e consultare gli errori. Da Cloudflare → Worker → **Deployments** puoi controllare le versioni e ripristinare una versione compatibile con la migrazione SQLite v1.
4. In Cloudflare → Worker `universal-ai-council` → **Settings → Variables and Secrets**, aggiungi i segreti `COUNCIL_KEY` (chiave casuale di almeno 24 caratteri) e, per agenti esterni, `COUNCIL_AGENT_KEY` (chiave casuale distinta di almeno 24 caratteri).
5. Apri l’URL del job in Chrome su Android, accedi e usa **Aggiungi alla schermata Home → Installa**. Le discussioni richiedono connettività.

## Modelli senza registrazione

Il Worker invia le richieste a un elenco fisso di servizi pubblici. Non usa chiavi personali per l’inferenza e non usa percorsi di fatturazione. La chiave di accesso del Council protegge l’app e lo storico.

| Servizio | Modelli selezionati | Accesso |
| --- | --- | --- |
| OVHcloud | DeepSeek V4.1 Flash, GPT-OSS 20B/120B, Laguna XS 2.1, Qwen3.8 27B, Gemma 4 26B, Olala Mini | Anonimo, senza credenziali personali; disponibilità variabile |
| AI Horde | Apertus 8B, Qwen 4 35B | Codice anonimo pubblico `0000000000`; capacità dei volontari variabile |
| Kilo | Reflection Beam, Nemotron Super VL, Muse Ember | Sperimentali, rotte gratuite verificate; solo prompt non riservati, nessun accesso implicito come riserva se non scelti |

Catalogo di 12 modelli, 10 famiglie. Massimo due varianti per famiglia. I vecchi ID restano leggibili nello storico ma non sono selezionabili in nuovi turni; Continua usa una selezione attiva se quella precedente non è più valida. Le prove qualitative e specialistiche sono documentate nel ramo di ricerca `council/anonymous-probe-20261211`, run 48766971223 e 48767188007. Qwen3.8 ha risposto nel probe con un solo messaggio user; la compatibilità del formato Council va verificata dal vivo. I modelli deboli, alias con instradamento opaco e fornitori non certificati restano esclusi.

Il Worker conserva l'attesa Retry-After del fornitore. In caso di HTTP 429 sospende tutte le rotte dello stesso provider per il tempo indicato (almeno 60 secondi), senza cercare di aggirare il limite. Le risposte individuali già ricevute rimangono consultabili. I modelli in pausa sono disabilitati nella selezione; le risposte interrotte per limite di token non sono conteggiate come complete. La sintesi privilegia GPT-OSS 120B, DeepSeek e Laguna, con riserve di altri provider e al massimo due tentativi effettivi. Le rotte sperimentali Kilo sono riserve solo quando selezionate esplicitamente. Il limite interno sale a 180 chiamate al giorno, inclusi i recuperi e la sintesi; almeno una chiamata è riservata alla sintesi. Non inviare dati personali o riservati ai provider esterni.

### Evidenza del collaudo anonimo

L’11 dicembre 2026 il [run GitHub Actions](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/48764135960) ha ricevuto tre risposte reali da Mistral Small, Nemotron Lightning e Apertus 8B, poi una sintesi collettiva, in circa 14,4 secondi. Una prova separata ha mostrato una quota OVH esaurita per Mistral: due modelli hanno risposto comunque e la sintesi è stata completata. I test inviano solo domande generiche.

## API e MCP

`GET /api/models` elenca i modelli gratuiti. `GET /api/discussions` elenca lo storico e `GET /api/discussions/{id}` legge i risultati. `POST /api/discussions` avvia con `{"prompt":"…","models":["ovh/deepseek-v4-flash","horde/apertus-8b"]}`. `POST /api/discussions/{id}/action` accetta `{"action":"continue|deep|correct|stop|repeat","note":"…"}`.

`POST /mcp` supporta Streamable HTTP con risposte JSON per `list_discussions`, `get_discussion` e `start_discussion`. Il client deve poter inviare `Authorization: Bearer <COUNCIL_AGENT_KEY>`. Per GPT, Muse e Codex va verificato il supporto effettivo alla configurazione del client e alla stessa autenticazione. Il Council interroga i servizi anonimi elencati sopra. L’integrazione con i singoli agenti è da collaudare sui rispettivi client.

## Collaudo di accettazione su Android

Usa una domanda sintetica. Annota modello dello smartphone, versione Chrome, commit o deployment, ora, ID della discussione e risultati osservati.

- [ ] Aprire il deploy HTTPS in Chrome, installare dalla schermata Home e riaprire come PWA.
- [ ] Accedere, caricare il catalogo, avviare con i modelli gratuiti preselezionati e verificare che le risposte appaiano prima della sintesi.
- [ ] Provare Continua, Approfondisci e una Correzione durante un turno. Interrompere un turno attivo. Ripetere e verificare la nuova discussione.
- [ ] Chiudere la PWA durante un turno e riaprirla. Verificare che storico, interventi e risultati siano recuperabili.
- [ ] Scaricare Markdown, aprirlo e condividere il risultato dal menu Android.
- [ ] Verificare la quota e un errore del fornitore su dati sintetici o con un ambiente di prova. Verificare che l’archivio richieda accesso dopo l’uscita.
- [ ] Controllare da Android un run Actions, i segreti Cloudflare e le versioni del Worker. Verificare un client API/MCP compatibile.

I test di accesso e quota usano SQLite. Per il confronto con inferenza reale esegui il workflow con **live** selezionato. Il requisito Android rimane aperto fino alla prova del deploy sul dispositivo.


## Verifiche indipendenti e qualità
La versione candidata riunisce revisione anonima nei turni Continua/Approfondisci, prove strutturate salvate prima delle chiamate AI e consultabili anche quando la sintesi fallisce, e registro storico autenticato GET /api/quality.
Per i controlli facoltativi aggiungi una riga esplicita alla domanda:
- Calcolo verificabile: 6800-(4800+350+250)
- Statistica verificabile: 18;2;11;7;9
- Logica verificabile: A -> B; A; ? B
- Fonte DOI verificabile: 10.1038/171737a0
- Fonte biomedica verificabile: 10.1038/171737a0
- Fonte PMID verificabile: 13054692
I controlli certificano soltanto i dati/formule o i metadati recuperati, non la verità dell'intera risposta. Le fonti esterne non ricevono l'intera domanda, ma soltanto il DOI/PMID esplicito; i fornitori AI ricevono le domande, quindi non inserire dati riservati. Europe PMC ha restituito metadati reali per il DOI noto, ma due timeout per l'articolo ritrattato; PubMed ha restituito la classificazione esplicita in un test reale. L'assenza di un flag non garantisce assenza di ritrattazione.

## Checkpoint di rilascio (11 dicembre 2026)
Il candidato consolida le modifiche di Work e le verifiche sperimentali, con 33/33 test offline nel run 48796173131. Il preflight del piano in sola lettura (run 48785916993) ha confermato Workers Free sull'account osservato. Il preflight dedicato (run 48796223051) ha però rilevato assenza di COUNCIL_FREE_ACCOUNT_ID e COUNCIL_CLOUDFLARE_API_TOKEN. Non effettuare deploy senza queste configurazioni e un controllo del piano aggiornato. Nessun segreto va scritto nel repository pubblico; il token letto per il piano non è prova di permesso di scrittura del Worker. Il deploy resta manuale; niente merge a main o pubblicazione implicita. Il collaudo effettivo su Android rimane aperto.
