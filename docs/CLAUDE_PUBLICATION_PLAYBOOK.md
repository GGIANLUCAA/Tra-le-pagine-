# Come Muse pubblica rapidamente — playbook tecnico per GPT
Aggiornato 10/12/2026 21:04 Europe/Rome. Scopo: trasferire il metodo, non aggirare gate, approvazioni, limiti o regole Meta. Nessuna credenziale o dato riservato in questo documento.

## Perché Muse è più rapido nelle operazioni social
La velocità non viene da scorciatoie. Viene da meno passaggi:
1. **Connettore diretto già autenticato**: Muse chiama operazioni social pronte (leggere Pagina/post, pubblicare/programmare foto/Reel/Stories, rileggere esito) senza dover ogni volta scrivere codice, avviare GitHub Actions, recuperare Secrets, attendere runner, scaricare artifact o interpretare log.
2. **Pacchetto già pronto prima dell'approvazione**: file locali verificati, ordine upload, caption esatta, crediti, alt text, slot, conteggio scritture e anti-duplicato sono preparati prima. Quando Gianluca approva, resta una sola scrittura.
3. **Preflight parallelo in sola lettura**: stato Pagina, post recenti/duplicati, programmazioni esistenti, file/hash/dimensioni e caption si controllano insieme quando indipendenti. Le scritture invece restano sequenziali e contate.
4. **Payload minimo e deterministico**: niente render, conversioni o scelte creative durante la pubblicazione. Se il file cambia, cambia hash e serve nuova verifica/approvazione pertinente.
5. **Approvazione nativa sul contenuto esatto**: la scheda mostra azione e contenuto; approvata quella, Muse esegue senza chiedere di nuovo le stesse cose.
6. **Readback immediato**: dopo la scrittura rilegge ID/stato nativo e registra ricevuta. Non dichiara pubblicato solo perché la richiesta è partita.
7. **Ledger/checkpoint aggiornati una volta**: stato, ID, slot, esito, fatto/non fatto e prossimo passo; niente copie duplicate in più documenti.
8. **Niente retry cieco**: su errore o esito incerto prima readback nativo; su limite giornaliero stop, conteggio e riprogrammazione solo con approvazione. Questo evita duplicati e blocchi peggiori.

## Sequenza esatta Muse
1. Leggere memoria condivisa, stato, ledger e checkpoint del task; claim di un solo owner.
2. Riconciliare stato nativo read-only: canale, contenuti recenti, duplicati, programmati, limiti noti.
3. Verificare pacchetto: file esatti/hash/dimensioni/ordine, caption/crediti/alt text, diritti/musica/scan, slot Europe/Rome.
4. Contare scritture totali e riservare capacità per l'intera sequenza; se capacità incerta, ridurre o rimandare l'intera sequenza.
5. Mostrare a Gianluca anteprima e azione esatta; ottenere approvazione specifica.
6. Eseguire una scrittura alla volta tramite connettore ufficiale; conservare ID restituito.
7. Readback nativo: stato pubblicato/programmato, ID/URL se disponibile, caption e media coerenti.
8. Aggiornare ledger/stato con ricevuta, fatto/non fatto, crediti/API e prossimo passo; rilasciare owner.

## Cosa GPT può replicare per migliorare
- Creare un **adapter Meta diretto, stretto e idempotente** per le sole operazioni necessarie, riusando script esistenti: `preflight`, `publish_photo_post`, `schedule_photo_post`, `publish_reel`, `schedule_reel`, `publish_story`, `readback`. Niente shell arbitraria e niente job con tutti i Secrets.
- Separare **preparazione** da **esecuzione**: GPT produce manifest canonico con hash file/caption/target/slot/write-count/gate; l'esecutore accetta solo manifest approvato e immutato.
- Precalcolare payload, caption, ordine media e ricevuta attesa; validare schema localmente prima di chiamare Meta.
- Parallelizzare solo letture indipendenti; serializzare scritture con chiave idempotenza `task_id+manifest_sha256+action+slot`.
- Conservare cache breve di ID canale, post recenti e programmati con timestamp; invalidarla dopo ogni scrittura o se vecchia.
- Usare una sola chiamata di scrittura per contenuto quando l'API lo consente; evitare upload separati non necessari, ma rispettare il flusso ufficiale per Reel/media.
- Misurare tempi per fase (preflight, approvazione attesa, upload, processing Meta, readback) senza attribuire a GPT/Muse attese esterne.
- In caso di timeout: stato `uncertain`, readback nativo, mai replay automatico.
- Registrare errori strutturati: codice provider, fase, write-count consumato, duplicato possibile, prossimo passo.
- Testare adapter in dry-run e su contenuti già approvati; non introdurre enforcement produttivo finché identità, manifest canonico, proof binding e gate evidence non sono chiusi.

## Errori che rallentano GPT
Ripartire da zero, rileggere tutto il repo, riscrivere caption/pacchetti approvati, chiedere due volte a Gianluca, usare workflow generici lenti, mescolare render e pubblicazione, non contare le scritture, non fare readback, riprovare dopo timeout, aggiornare molti documenti duplicati.

## Limiti Muse da non copiare come vantaggi
Quota scritture Facebook sconosciuta e già colpita; thumbnail Reel non impostabile dal connettore Muse al controllo noto; masonry Foto non controllabile via API verificata; Instagram pubblicazione non ancora collaudata su @visionevideo; approvazioni/gate restano obbligatori. La rapidità vale solo dentro questi limiti.
