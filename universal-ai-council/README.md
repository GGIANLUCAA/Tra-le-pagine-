# Universal AI Council

## 11. Android Only

L’intero flusso si gestisce da Android. Chrome apre e installa la PWA. GitHub web e Codex gestiscono codice e revisioni, GitHub Actions esegue build, test e deploy, Cloudflare esegue le discussioni, conserva lo storico e custodisce i segreti. Tutti i comandi dei workflow vengono eseguiti dai runner cloud.

Il Council avvia da 2 a 5 modelli nello stesso turno e salva ciascuna risposta appena arriva. Dopo le risposte produce una sintesi. La PWA aggiorna lo stato durante il turno. **Continua** confronta i risultati precedenti tra i modelli, **Approfondisci** indaga i punti aperti, **Correggi** può sostituire il turno attivo con uno aggiornato, **Interrompi** annulla il turno e **Ripeti** crea una nuova discussione con la domanda originale. Lo storico resta disponibile dopo la chiusura dell’app. La PWA consente download Markdown e condivisione Android. L’archivio ha paginazione. Ogni discussione può contenere fino a 12 turni.

## Uso quotidiano da Android

Apri il Council, scrivi una domanda e tocca **Avvia confronto**. Il Council preseleziona fino a tre modelli gratuiti disponibili, dando precedenza a famiglie diverse. Tocca **Modifica** per scegliere altri modelli o consultare la quota. La barra in basso porta a **Nuova**, **Ultima** e **Storico**. Durante il confronto trovi **Continua** o **Interrompi** in basso e gli altri comandi in **Azioni**. Tocca una scheda per leggere la risposta del singolo modello. Da **Menu → Installa app** puoi aggiungere il Council alla schermata Home.

## Attivazione da Android

1. Nel pannello Cloudflare **Workers & Pages**, verifica che l’account destinato al Council sia sul piano **Workers Free** e abbia il sottodominio workers.dev attivo. Il deploy usa un Worker dedicato con un Durable Object SQLite. Usa un account Free per evitare addebiti anche con il crescere dello storico.
2. In GitHub, apri **Settings → Secrets and variables → Actions**. Imposta la variabile `COUNCIL_FREE_ACCOUNT_ID` con l’ID dell’account verificato e il secret `COUNCIL_CLOUDFLARE_API_TOKEN` con un token già disponibile, limitato a **Workers Scripts: Edit** per quell’account. Gestisci i segreti nei pannelli dei servizi. Il repository è pubblico.
3. Quando il workflow è su `main`, apri **Actions → Universal AI Council → Run workflow** e seleziona l’opzione deploy. Usa l’URL riportato dal job. Senza l’opzione selezionata vengono eseguiti solo i test. Da GitHub web puoi rilanciare il job e consultare gli errori. Da Cloudflare → Worker → **Deployments** puoi controllare le versioni e ripristinare una versione compatibile con la migrazione SQLite v1.
4. In Cloudflare → Worker `universal-ai-council` → **Settings → Variables and Secrets**, aggiungi i segreti `COUNCIL_KEY` (chiave casuale di almeno 24 caratteri), `OPENROUTER_API_KEY` (chiave già disponibile) e, per agenti esterni, `COUNCIL_AGENT_KEY` (chiave casuale distinta di almeno 24 caratteri).
5. Apri l’URL del job in Chrome su Android, accedi e usa **Aggiungi alla schermata Home → Installa**. Le discussioni richiedono connettività.

Il Council usa solo varianti OpenRouter `:free` e imposta a zero il prezzo massimo consentito per richiesta, input e output. Niente instradamento verso modelli a pagamento. Le risposte 429, gli errori di credenziali e i timeout restano visibili per modello. Il Council ammette al massimo 45 tentativi al giorno, inclusa la sintesi, con azzeramento a mezzanotte UTC. Le quote effettive possono essere condivise con altri strumenti che utilizzano la stessa chiave. Il catalogo è aggiornabile dalla PWA.

## API e MCP

`GET /api/models` elenca i modelli gratuiti. `GET /api/discussions` elenca lo storico e `GET /api/discussions/{id}` legge i risultati. `POST /api/discussions` avvia con `{"prompt":"…","models":["…:free","…:free"]}`. `POST /api/discussions/{id}/action` accetta `{"action":"continue|deep|correct|stop|repeat","note":"…"}`.

`POST /mcp` supporta Streamable HTTP con risposte JSON per `list_discussions`, `get_discussion` e `start_discussion`. Il client deve poter inviare `Authorization: Bearer <COUNCIL_AGENT_KEY>`. Per GPT, Muse e Codex va verificato il supporto effettivo alla configurazione del client e alla stessa autenticazione. Il Council interroga OpenRouter. L’integrazione con i singoli agenti è da collaudare sui rispettivi client.

## Collaudo di accettazione su Android

Usa una domanda sintetica. Annota modello dello smartphone, versione Chrome, commit o deployment, ora, ID della discussione e risultati osservati.

- [ ] Aprire il deploy HTTPS in Chrome, installare dalla schermata Home e riaprire come PWA.
- [ ] Accedere, caricare il catalogo, avviare con i modelli gratuiti preselezionati e verificare che le risposte appaiano prima della sintesi.
- [ ] Provare Continua, Approfondisci e una Correzione durante un turno. Interrompere un turno attivo. Ripetere e verificare la nuova discussione.
- [ ] Chiudere la PWA durante un turno e riaprirla. Verificare che storico, interventi e risultati siano recuperabili.
- [ ] Scaricare Markdown, aprirlo e condividere il risultato dal menu Android.
- [ ] Verificare la quota e un errore del fornitore su dati sintetici o con un ambiente di prova. Verificare che l’archivio richieda accesso dopo l’uscita.
- [ ] Controllare da Android un run Actions, i segreti Cloudflare e le versioni del Worker. Verificare un client API/MCP compatibile.

Gli scenari automatizzati usano SQLite e risposte sintetiche. Il requisito rimane aperto fino a una prova completa sul dispositivo Android con Cloudflare e modelli reali.
