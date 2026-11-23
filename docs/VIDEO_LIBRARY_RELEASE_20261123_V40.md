# Video Library Studio — rilascio dossier completi V40 (23 novembre 2026)

## Stato verificato
- Worker Cloudflare `video-library-studio` **versione 40**, ID `1d631117-d4bc-4533-ad8e-70f480b079b2`, distribuito sul 100% delle richieste alle 17:25:27 UTC.
- Versione precedente da ripristinare se necessario: **v39**, `98e00df3-71dd-4afd-9c6a-5021896eb8c1`.
- Deployment: `9c1d355e-7bd0-47a0-9e30-190cb798681d`.
- Sorgenti preparati e verificati nella PR #390, integrazione della nuova pagina #389 e protezioni di accesso #384.
- Le versioni originali di ciascun MP4 e JPEG sono rimaste in R2; **nessuna scrittura o eliminazione** di oggetti per questo rilascio.

## Esperienza proprietario e visitatore
- Ogni video con chiave reale e metadati pubblicabili ha una pagina unica `/watch/<filename>.mp4`, poster JPEG reale, player, MP4 e download.
- Dopo autenticazione proprietario, la pagina recupera il dossier editorial via API già esistente: quattro post social, 48 campi, fonti, note di regia, allegati e ZIP testuale o completo quando disponibili.
- Il pulsante **Copia dossier integrale JSON** esporta i dati del singolo video senza token.
- Il pulsante GPT prepara un prompt relativo alle lacune: prima recupero originali, poi ricostruzione di nuovi testi se l'originale manca. La generazione e il salvataggio **non sono automatici**. Le bozze vanno controllate.
- I visitatori non vedono i materiali privati. Il proprietario può continuare a visualizzare e revisionare i file nel suo ambiente autenticato.

## Verifiche e compatibilità
- Test del dossier, 48 campi, privacy e ZIP: **SUCCESS** in GitHub Actions.
- Test HTTPS della versione 40 prima del rilascio: **SUCCESS**; pagina /watch, API, Range 206 su MP4 di prova, accesso anonimo al dossier editoriale rifiutato (401).
- Conteggio catalogo alla prova: **593 voci pubbliche su vecchia e nuova versione; differenza 0**.
- Test HTTPS dopo il rilascio: vedere workflow `Video Library Studio — Editorial Dossier and ZIP`, controllo `Verify published complete video dossier and public access safely` nella PR #390.
- Video di prova: https://video-library-studio.600led.workers.dev/watch/01_ARBO_WILD_HUNT_ARTVISION_REEL.mp4
- Poster reale: https://video-library-studio.600led.workers.dev/cover/01_ARBO_WILD_HUNT_ARTVISION_REEL

## Avvertenza tecnica fondamentale
La versione live originale di `video-library-studio` contiene **tre moduli** (`worker.js`, `studio-api.mjs`, `workspace-api.mjs`), mentre `integrations/video_library_laboratorio/workspace-base.mjs` nel repository rappresenta soltanto la base funzionale, **non** il pacchetto live completo.
La v40 è stata derivata conservando **tutti e tre** i moduli e mantenendo i binding esistenti `VIDEOS` (R2) e `ADMIN_KEY_SHA256` (segreto, non esportato).
**Non sostituire il Worker live caricando direttamente solo `workspace-base.mjs`**: interromperebbe funzioni già presenti. Per aggiornare, partire dalla versione distribuita e integrare le modifiche mantenendo moduli e binding.

## Ripristino
In caso di regressione, creare un nuovo deployment Worker `video-library-studio` con `strategy: percentage` e `versions: [{version_id: "98e00df3-71dd-4afd-9c6a-5021896eb8c1",percentage:100}]` senza toccare R2. Prima verificare l'ultima versione distribuita per evitare corse con altri rilasci.

## Ambito
Nessuna operazione sulle autorizzazioni editoriali, sugli MP4 in revisione, né nuove automazioni o spese API.
