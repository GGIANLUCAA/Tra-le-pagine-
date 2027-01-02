# Centro di produzione — collegamento Cloudflare + GitHub Actions V2

**Stato successivo, 30/11/2026:** distribuito sul servizio esistente e prima
consegna reale GitHub Actions riuscita. Vedere
[studio online e guida Android](STUDIO_LIVE_ANDROID_20261130.md) per prove,
guasti corretti e limiti residui. Le indicazioni «non ancora distribuito» e
«attivazione da completare» sotto descrivono lo stato storico del 23 novembre.

## Risultato

Implementato un secondo backend per il centro già costruito: **Worker + bucket
R2 privato + runner standard GitHub Actions**. Questo percorso non richiede un
server FFmpeg sempre acceso o Cloudflare Containers. Il backend Python locale
rimane utilizzabile; il design e le API principali restano gli stessi.

**Il nuovo percorso è collaudato localmente, non ancora distribuito online.**
Non è stato avviato il nuovo job di produzione su GitHub reale e non sono stati caricati materiali
nel cloud. Nessuna pubblicazione di video, acquisto, generazione API o merge.

## Cosa cambia per chi usa Android

Il pulsante **Crea il video** può inviare il progetto al runner GitHub. Il
telefono può chiudere la pagina: quando il collegamento sarà attivo, il lavoro
continuerà su Actions e i risultati torneranno nello studio privato.

- Percorsi pronti e upload di un nuovo artista conservati.
- Immagini caricate una per volta, con SHA256: massimo 30 MiB per immagine e
  128 MiB totali; ordine, fonti, licenze e tempi restano associati.
- Stato reale da GitHub e dai passaggi completati dal renderer, senza ETA o
  percentuali inventate.
- MP4, copertina, poster, ZIP di consegna e progetto con originali conservati
  privatamente. Nessuna importazione automatica nella videoteca pubblica.
- Prima del render l'export cloud è **ricetta e riferimenti JSON**; dopo il
  render è disponibile lo ZIP con gli originali. Il backend locale conserva
  anche l'export ZIP prima del montaggio.
- Accesso owner con una chiave GitHub del repository, inserita nell'interfaccia
  HTTPS, mai nella chat. Serve Actions in lettura/scrittura e accesso al
  repository. La sessione dura otto ore ed è cifrata in cookie Secure,
  HttpOnly, SameSite Strict; niente token in localStorage o negli asset web.

Il render diretto continua a riguardare i ritratti musicali d'artista; gli
altri motori non sono stati dichiarati integrati. Output reale 720×1280 a
30 fps. Uno storyboard non è un'anteprima del movimento o dell'audio finale.

## Costi e regole

Il repository è stato verificato **pubblico** tramite connettore GitHub.
La documentazione ufficiale conferma che i [runner standard nei repository
pubblici sono gratuiti](https://docs.github.com/en/actions/concepts/billing-and-usage).
Il job usa esclusivamente `ubuntu-latest`: nessun larger runner, GPU, piano
Containers o cache/artifact aggiuntivo. I risultati vengono trasferiti nel
bucket privato, senza `upload-artifact`, Release o commit di MP4 nel repository.

R2/Worker consumano le quote dell'account Cloudflare: **non si dichiara che
tutto l'hosting sia gratuito senza controllare l'utilizzo reale**. Il seed
preparato occupa 317.606.080 byte, circa 303 MiB, inclusi i master precedenti.
Quota e accesso pubblico del bucket vanno verificati prima di attivarlo.

Limite prudente: cinque avvii al giorno, prenotati tramite confronto atomico
R2; richieste duplicate o concorrenti dello stesso progetto non effettuano
due dispatch. Un POST GitHub dall'esito ambiguo diventa `dispatch_unknown`:
non viene ripetuto automaticamente. Il centro cerca la run esatta per nome e
commit; dopo 30 minuti senza un runner osservato segnala l'interruzione.
La coda owner preesistente rimane separata; non è stato aggiunto un cron.

## Collegamento tecnico

- `site/production-gateway.mjs`: sessione owner, progetti, upload in streaming,
  registro R2, dispatch, riconciliazione della run, accesso privato ai file.
- `src/studio_actions_runner.py`: scarica soltanto le sorgenti assegnate,
  verifica hash e immagini, materializza la regia e usa il renderer/packager
  esistenti. Ricarica file verificati tramite identità OIDC GitHub.
- `.github/workflows/cinematic-director-v23.yml`: riuso del workflow manuale
  già presente su main, eseguito sul **ramo dedicato**. Il valore riservato
  `brief_path=studio-job:<id>` seleziona il job privato; gli altri brief
  conservano il percorso precedente. Nessun nuovo input necessario su main.
- `scripts/prepare-studio-cloud.py`: prepara gli oggetti da caricare; non li
  carica. Il seed locale è `/workspace/studio-cloud-seed-v2/objects.json`:
  91 oggetti, tre percorsi, hash originali verificati. Non azzera l'indice
  di progetti e produzioni di un'installazione esistente.
- `integrations/studio-production/wrangler.github-actions.toml`: configurazione
  pronta alla revisione, con esecuzione **disabilitata** e SHA da impostare.
- `scripts/build-control-center-preview.mjs`: include il nuovo backend nel
  bundle e conserva il pannello di consultazione e il binding `VIDEO_LIBRARY`.

Il runner riceve un'identità GitHub temporanea: il Worker ne verifica firma
RSA, issuer, audience, scadenza, account owner, repository pubblico, workflow,
ramo, SHA del codice e del workflow, run, tentativo e nome della produzione osservato tramite API GitHub. Un altro runner non può
prendere in carico una produzione già assegnata. Nessun PAT o token provider
viene passato al job. I file non diventano scaricabili prima di QA e verifica
di presenza, dimensione e SHA di tutta la consegna.

Gli originali del bucket sono indirizzati per hash e i progetti mantengono i
loro riferimenti. Un **bucket dedicato senza accesso r2.dev/custom domain**
evita che i Worker della videoteca pubblica possano leggere questi risultati.
Il protocollo OIDC non approva diritti o qualità artistica: restano distinti.

## Prove nuove effettivamente eseguite

| Controllo | Risultato |
| --- | --- |
| Nuovi test gateway cloud | 13 PASS: sessione, origine, snapshot, idempotenza, concorrenza, cinque avvii/giorno, OIDC, QA incompleto, cancellazione e Range |
| Proxy e centro preesistente, dopo modifica del collegamento | 39 PASS |
| Follow-up mirati dopo adeguamenti | Payload compatibile `brief_path`, Range 416 e identità OIDC/SHA verificati; nessun nuovo render ripetuto |
| YAML workflow e policy del nuovo job | Manuale, ramo dedicato, repository pubblico, runner standard, permessi contents read + id-token write, niente provider secrets |
| Bundle Worker | Generato e sintassi verificata |
| Preparazione materiali | 91 oggetti, circa 303 MiB, zero upload |
| Browser mobile + gateway + runner Python | **Percorso completo PASS**, compreso render reale e download ZIP |

La prova browser ha usato Chromium con viewport Android 390×844, due opere
autentiche dalla cache, un certificato HTTPS locale e le vere implementazioni
di interfaccia, gateway, identità firmata, renderer, packager e trasferimento.
**GitHub dispatch/JWKS e R2 erano test double locali**, non account reali.
È stato verificato un solo dispatch, progresso dal renderer, file restituiti
all'API privata, player 720×1280, durata 8,6 secondi, ZIP CRC valido, nessun
errore JavaScript e nessuno scorrimento orizzontale. Non si dichiara collaudata
una run ospitata da GitHub o un telefono fisico.

Risultati: `reports/studio-production-20261123/cloud-v2/`. Riproduzione manuale:
avviare `tests/studio_cloud_http_fixture.mjs` con seed e certificato loopback,
quindi `tests/studio_cloud_browser.py` con cache sorgenti e directory di prova.
Non è un render automatico aggiunto a ogni push o PR.

Sono stati controllati 486 workflow locali e i nove nuovi workflow presenti
sul ramo remoto aggiornato. I file previsti per questa consegna non
corrispondono ai loro trigger `push`: caricare il codice sul ramo dedicato non
avvia le produzioni Nazca, le voci o gli altri batch. I controlli via connettore
sono letture; non costituiscono un avvio di Actions.

## Attivazione da completare

1. Conservare gli aggiornamenti remoti del ramo, caricare soltanto i file del
   centro e le dipendenze necessarie, senza modificare main o fare merge.
2. Verificare quota Cloudflare, creare/selezionare il bucket dedicato privato
   e caricare il seed, mantenendo disabilitato qualunque accesso pubblico.
3. Impostare un secret casuale `STUDIO_SESSION_SECRET` e il commit verificato
   come `STUDIO_CODE_SHA`. Non inserire chiavi GitHub in file o messaggi.
4. Distribuire il bundle con `STUDIO_EXECUTION_ENABLED=false`, verificare
   accesso, materiali e preview sul vero URL `/studio`.
5. Dopo autorizzazione al deploy e verifica dell'accesso owner, abilitare
   l'esecuzione e collaudare **una** produzione sul runner reale, quindi
   riproduzione e download dal sito Android. Pubblicazione video separata.

Il codice non aggira il precedente divieto di deploy senza autorizzazione.
La preparazione e i test sono concreti; l'attivazione pubblica non è stata
dichiarata completata per deduzione dal successo del test locale.

## Verifica successiva sul ramo remoto e correzione CI

Il codice è stato caricato sul ramo dedicato, preservando il commit remoto
`59a0de813f02d41f522e21ef2c7b2b81af5f90f6`, con commit
`119b82d882c9c0d3f1d74a6c123c241ce0129531`. Il ramo aveva già la PR #277
aperta: il push ha attivato dieci controlli `pull_request/synchronize`,
anche se nessun trigger `push` corrispondeva ai file della consegna.
Questo effetto della PR esistente non era compreso nel controllo iniziale.

Cinema V23 run **45097914631**, 23/11/2026 ore 02:02 UTC: il controllo
Node del centro è passato, mentre il test Python della CLI è fallito con
`invalid choice: compose-direction`. Mancava nella consegna del ramo la
dipendenza `src/video_director_v13.py`, già implementata e provata localmente.
Aggiunta la dipendenza; il solo test CLI coinvolto è passato localmente.
Nessun errore del renderer MP4 era implicato.

Quattro workflow legacy (first five, next three, Evelyn De Morgan e Vrubel)
renderizzavano interi filmati ad ogni sincronizzazione della PR. Per evitare
ulteriori ripetizioni, conservano script, matrici, render e artefatti, ma ora
la PR esegue soltanto compilazione Python. Il render è su `workflow_dispatch`,
senza cron. I nuovi ingressi manuali di questi quattro workflow richiedono
la registrazione del file sul ramo predefinito prima di essere richiamabili:
non sono stati dichiarati già operativi e nessun merge è stato eseguito.
Il centro usa invece Cinema V23, che esiste già su main.

Questa correzione viene consegnata con commit separato e verificata sulla
nuova CI. Non si tratta di un retry del job di produzione, che resta inattivo.
