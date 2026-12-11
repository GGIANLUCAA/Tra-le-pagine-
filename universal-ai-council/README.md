# Universal AI Council

## 11. Android Only

L’intero flusso si gestisce da Android. Chrome apre e installa la PWA. GitHub web e Codex gestiscono codice e revisioni, GitHub Actions esegue build, test e deploy, Cloudflare esegue le discussioni, conserva lo storico e custodisce i segreti. Tutti i comandi dei workflow vengono eseguiti dai runner cloud.

Il Council avvia da 2 a 5 modelli nello stesso turno e salva ciascuna risposta appena arriva. Dopo le risposte produce una sintesi. La PWA aggiorna lo stato durante il turno. **Continua** confronta i risultati precedenti tra i modelli, **Approfondisci** indaga i punti aperti, **Correggi** può sostituire il turno attivo con uno aggiornato, **Interrompi** annulla il turno e **Ripeti** crea una nuova discussione con la domanda originale. Lo storico resta disponibile dopo la chiusura dell’app. La PWA consente download Markdown e condivisione Android. L’archivio ha paginazione. Ogni discussione può contenere fino a 12 turni.

## Uso quotidiano da Android

All’accesso, **Resta connesso su questo dispositivo** conserva la sessione per 30 giorni. Apri il Council, scrivi una domanda e tocca **Avvia confronto**. Il Council propone Mistral Small, Nemotron Lightning e Apertus 8B, su tre servizi indipendenti. Tocca **Modifica** per scegliere altri modelli o consultare la quota. **Seleziona tutti** include l’intero catalogo nello stesso confronto. Per limitare i picchi, il Worker invia gruppi fino a cinque richieste in parallelo, con al massimo due per servizio, e mostra ogni risposta appena arriva. **Selezione consigliata** ripristina tre opzioni disponibili. La barra in basso porta a **Nuova**, **Ultima** e **Storico**. Durante il confronto trovi **Continua** o **Interrompi** in basso e gli altri comandi in **Azioni**. Tocca una scheda per leggere la risposta del singolo modello. Da **Menu → Installa app** puoi aggiungere il Council alla schermata Home.

## Attivazione da Android

1. Nel pannello Cloudflare **Workers & Pages**, verifica che l’account destinato al Council sia sul piano **Workers Free** e abbia il sottodominio workers.dev attivo. Il deploy usa un Worker dedicato con un Durable Object SQLite. Usa un account Free per evitare addebiti anche con il crescere dello storico.
2. In GitHub, apri **Settings → Secrets and variables → Actions**. Imposta la variabile `COUNCIL_FREE_ACCOUNT_ID` con l’ID dell’account verificato e il secret `COUNCIL_CLOUDFLARE_API_TOKEN` con un token già disponibile, limitato a **Workers Scripts: Edit** per quell’account. Gestisci i segreti nei pannelli dei servizi. Il repository è pubblico.
3. Quando il workflow è su `main`, apri **Actions → Universal AI Council → Run workflow** e seleziona l’opzione deploy. Usa l’URL riportato dal job. Senza l’opzione selezionata vengono eseguiti solo i test. Da GitHub web puoi rilanciare il job e consultare gli errori. Da Cloudflare → Worker → **Deployments** puoi controllare le versioni e ripristinare una versione compatibile con la migrazione SQLite v1.
4. In Cloudflare → Worker `universal-ai-council` → **Settings → Variables and Secrets**, aggiungi i segreti `COUNCIL_KEY` (chiave casuale di almeno 24 caratteri) e, per agenti esterni, `COUNCIL_AGENT_KEY` (chiave casuale distinta di almeno 24 caratteri).
5. Apri l’URL del job in Chrome su Android, accedi e usa **Aggiungi alla schermata Home → Installa**. Le discussioni richiedono connettività.

## Modelli senza registrazione

Il Worker invia le richieste a un elenco fisso di servizi pubblici. Non usa chiavi personali per l’inferenza e non usa percorsi di fatturazione. La chiave di accesso del Council protegge l’app e lo storico.

| Servizio | Modelli disponibili nel Council | Accesso |
| --- | --- | --- |
| [OVHcloud AI Endpoints](https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-getting-started) | Mistral Small 3.2, Llama 3.3 70B, Olala Mini, GPT-OSS 20B | Anonimo, senza intestazione di autenticazione |
| [Kilo Gateway](https://kilo.ai/docs/gateway/authentication) | Nemotron Lightning, Nemotron Nano Omni, Nemotron Super VL, Muse Ember | Anonimo, esclusivamente con gli ID `:free` verificati |
| [AI Horde](https://github.com/Haidra-Org/AI-Horde) | Apertus 8B, Llama 3.2 3B, Qwen 2.5 1.5B, Qwen 4 35B, Qwen 3.8 Flash Next, Gemma 4 E4B, Nanbeige 4.3 3B (sperimentale) | Codice anonimo pubblico `0000000000`; capacità dei volontari variabile |
| [Pollinations Classic](https://github.com/pollinations/pollinations/issues/6192) | Alias `openai-fast`, instradato a un modello dinamico | Sperimentale. Endpoint legacy con almeno 45 secondi fra le richieste della stessa installazione. Il nome dichiarato dal servizio compare nella scheda della risposta |
| [Hugging Face Spaces](https://huggingface.co/spaces/huggingface-projects/llama-2-13b-chat) | Llama 2 13B | Sperimentale. Demo ufficiale interrogata tramite l’API pubblica Gradio, senza token |

Nemotron usa un livello di ragionamento più breve, che durante il test ha lasciato spazio per una risposta finale. Olala Mini e GPT-OSS hanno restituito testo completo dopo l’aumento del limite di output e, per GPT-OSS, la riduzione del ragionamento. Gemma 31B e Liquid via Kilo, e Qwen 3.5 via OVHcloud, hanno restituito 429. Varianti diverse di Gemma e Qwen disponibili su AI Horde hanno risposto, come anche Nemotron Nano e Super su Kilo. LLM7 ha restituito 429 con attesa di un’ora e Faucet ha restituito 503. Non entrano nel catalogo fino a una prova riuscita. Free.ai resta fuori perché la documentazione richiede una chiave personale. Il demo Llama 2 7B di Hugging Face ha risposto, ma il 13B ha dato un risultato più pertinente nel confronto esplorativo.

La disponibilità cambia. Ogni modello mostra il proprio esito. Quando il fornitore indica quando riprovare, il Council conserva la pausa e mostra l’orario in **Modifica** e nella risposta di errore. **Aggiorna modelli** ricarica lo stato dopo la pausa. Dopo il primo giro, il Worker riprova una sola volta le richieste recuperabili, entro la quota residua. Il retry usa più tempo e, per i modelli con ragionamento, più spazio per la risposta. Se una risposta arriva al secondo tentativo compare **Recuperato**. Se arrivano meno di due risposte, il Worker prova modelli gratuiti di riserva se avevi scelto meno di cinque modelli, indicandoli come **Riserva**. Salta quelli in pausa e bilancia le riserve tra servizi diversi. Se almeno due rispondono, il servizio chiede a Llama una sintesi collettiva basata sulle loro risposte. Se la sintesi non riesce, prova un secondo modello gratuito entro la quota. Il limite totale è 45 chiamate al giorno, con azzeramento a mezzanotte UTC. Quando restano almeno tre chiamate, il Council accetta anche una selezione più ampia della quota residua. Dedica una chiamata alla sintesi e indica quali modelli non ha interrogato. Usa domande senza dati riservati perché il testo raggiunge fornitori esterni.

### Evidenza del collaudo anonimo

L’11 dicembre 2026 il [run GitHub Actions](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/48764135960) ha ricevuto tre risposte reali da Mistral Small, Nemotron Lightning e Apertus 8B, poi una sintesi collettiva, in circa 14,4 secondi. Una prova separata ha mostrato una quota OVH esaurita per Mistral: due modelli hanno risposto comunque e la sintesi è stata completata. I test inviano solo domande generiche.

## API e MCP

`GET /api/models` elenca i modelli gratuiti. `GET /api/discussions` elenca lo storico e `GET /api/discussions/{id}` legge i risultati. `POST /api/discussions` avvia con `{"prompt":"…","models":["ovh/mistral-small","kilo/nemotron-lightning"]}`. `POST /api/discussions/{id}/action` accetta `{"action":"continue|deep|correct|stop|repeat","note":"…"}`.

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
