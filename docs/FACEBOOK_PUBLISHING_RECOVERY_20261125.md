# Facebook / VisioneVideo — protocollo di recupero e pubblicazione (25 novembre 2026)

## Obiettivo
Evitare che la mancanza di una credenziale di storage o un download fallito fermi le pubblicazioni autorizzate. API Meta come via principale; niente TinyFish, costi o sponsorizzazioni aggiuntivi. Questa procedura non amplia le autorizzazioni editoriali o di pubblicazione.

## Caso di riferimento, verificato
- Dadd: GitHub Actions 45631573092, job 139265874711, recupero artifact 43179536522 via gh run download; job riuscito. Nessuna credenziale Cloudflare necessaria.
- Simberg: Actions 45632074873, job 139267645487, CLOUDFLARE_API_TOKEN vuoto, HTTP 400 al recupero dei byte, passaggio Meta saltato. Suddividere il file non risolve una credenziale assente. Non risulta programmato da quel job.
- Il master V218 e il suo ZIP risultano nella Library privata /ArtVision. Il master non è byte-identico all'export Facebook previsto: recuperarlo e verificare SHA, poi rigenerare solamente l'export sociale con le trasformazioni già autorizzate e la copertina corretta; non modificare il master né cambiare versione senza approvazione.

## Procedura operativa obbligatoria per contenuti autorizzati
1. Prima della programmazione: manifest privato con opera, versione, SHA256 e dimensioni di master, export, cover, testo, diritti, pagina, orario Europe/Rome e UTC, identificatore idempotente. Conservare master e backup verificati in due fonti private indipendenti quando possibile.
2. Preflight separato: verificare presenza della credenziale necessaria alla fonte prescelta (mai stampare valori), accesso reale ai byte, integrità, accesso Meta e disponibilità del contenuto. Non tentare download con token vuoto. Distinguere token mancante, scaduto, permesso negato, file assente ed errore transitorio.
3. Recupero: usare il pacchetto privato già approvato, oppure artifact GitHub accessibile e autorizzato, oppure copia privata Library/R2 già verificata. Se l'artifact è scaduto o la credenziale storage manca, passare a una fonte realmente indipendente. Repo pubblico: non pubblicare master, export, token o file privati nel repository o in artifact pubblicamente accessibili. Usare un canale privato autorizzato per il trasferimento. Non generare nuovamente il video o la voce solo per un download fallito.
4. Verificare hash, FFmpeg decode integrale, audio, formato verticale, corrispondenza opera/versione e copertina originale approvata; se serve un export sociale, registrare SHA proprio e trasformazioni. Nessuna sostituzione silenziosa.
5. Prima di ogni POST, riconciliare programmazione e post esistenti sulla pagina Meta; salvare ID restituito e stato. In caso di risposta ambigua, interrogare Meta prima di un retry; mai doppio invio alla cieca. Non eliminare o riprogrammare altri post per risolvere il singolo errore.
6. Dopo l'invio: leggere da Meta stato video, ID, orario e miniatura. Conferma orario distinta da riproducibilità e copertina effettiva. Registrare ricevuta privata. Se un singolo contenuto è bloccato, continuare le altre pubblicazioni già autorizzate, senza inventare nuove autorizzazioni.
7. Se entrambe le fonti falliscono, classificare BLOCKED_MEDIA_ACCESS, annotare causa e tentativi e chiedere solo l'intervento indispensabile. Non dichiarare programmato un Reel senza conferma Meta.

## Stato implementazione
Protocollo documentale; l'integrazione nei workflow, i test end-to-end, il trasferimento di Simberg e la verifica della sua programmazione restano da completare. Non dichiarare questo documento prova di una riparazione automatica.
