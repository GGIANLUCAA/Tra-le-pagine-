# ArtVision — Consegna oraria reale, 22/11/2026
## Golden Stairs — Edward Burne-Jones, 1880 — Critico Standard V350
**Stato:** nuova variante CRITICO STANDARD, già verificata tecnicamente e consegnata fisicamente all'utente; approvazione artistica owner PENDING. Dipinto selezionato #12 fra 30: il Cinema Standard preesistente NON è stato rifatto né modificato.

**Fonte museo/foto:** Tate Britain N04005, Edward Burne-Jones, *The Golden Stairs*, 1880. Fotografia Sailko CC BY 3.0 da Wikimedia Commons, 2658×4986 px, SHA256 `1aae2c1476ecf08f0dbf53b3d97d176dca34f1005ec1b32189b61907e346a108`. Foto originale ottenuta dal vero ZIP `REVIEW_PACKAGE.zip` dell'archivio Cinema originale artifact #13745888685, con checksum; **non** da video ricampionato e senza rifare le figure con AI. Attribuzione Sailko obbligatoria, diritti territoriali/commerciali ancora da verificare.

**Voce e musica:** un'unica generazione ElevenLabs Eleven v4 Marco Romeo 68,64 s, audio SHA256 `8c6ad669a8ca8c3132bdd0792f55b2217872cc456a7fa74dfe12b796bcb36fd0`. Conservarla e riutilizzarla per Museum e modifiche, senza nuovi POST. Musica vera Kevin MacLeod *Dreams Become Real* CC BY 4.0 ISRC `USUAN1500027`, 410 s, SHA256 `a8ea5df5f969ed8d898af7fe07eb4712233f03e9d83f7ebcc88d1c851f3171b0`. Copyright e modifiche creditati nei file.

**Regia:** sei blocchi narrativi con timing presi dal vero ElevenLabs alignment (non timecode inventati). Dal quadro intero verso le figure in alto, curve della scala, dettagli sugli strumenti, apertura intera quando si dice Tate/Burne-Jones, ultimo ritorno fluido al quadro con stesso titolo THE GOLDEN STAIRS e autore EDWARD BURNE-JONES dell'inizio, preset Critico V2. 171 parole, durata complessiva 73,467s. Review soggettiva necessaria.

**Errore riparato autonomamente:** primo render 44981638922 aveva preflight+voice success, ma il parametro FFmpeg musica `loudnorm TP=-10` era fuori range [-9,0]. Corretto in PR #378 (`TP=-8`) e avviato SOLO render da sorgenti/voice artifact già verificati, run **44981943781**, senza nuova chiave ElevenLabs né ripetizione TTS. Il nuovo HD ha superato la pipeline completa.

**Due file realmente verificati localmente (un solo nuovo slot):**
- Full HD 1080×1920 H.264/AAC 30fps, 73,473s, 38.712.926 byte, SHA256 `903be8844ba7622b45e43723f3b2e261992774b3f61efbc8ff4e0c78f97d4edb`.
- Android 720×1280 H.264/AAC 30fps, 73,473s, 25.030.682 byte, SHA256 `702aedef005cd70adfa882afbd91adb36e822964412fd54060f27c495947d774`.
- ZIP completo `ARTVISION_GOLDEN_STAIRS_V350_COMPLETO_ANDROID_HD.zip` con due veri MP4, cover V2, copione, crediti, quattro testi social, SRT, mappa scena-voce e QA, 65.082.954 byte, SHA256 `92ed7e22b2265c1822356a83dfa1303fcbae3e08dd152530f0a347d0dd809b95`, test ZIP CRC PASS.
- FFprobe durata/audio/video/dimensioni verificati; due decodifiche locali FFmpeg `-xerror` integrali PASS; contact sheet 12 istanti distribuiti su 73s visualizzata e coerente. Audio mix iniziale misurato **−23,2 LUFS** quindi corretto SOLO livello generale +7 dB con flusso video `copy`: audio finale **−16,3 LUFS e true peak −2,5 dBFS**. Gap voce/musica invariato, letto musicale target −38 LUFS preboost; non dichiarare target come misura separata effettiva. Nessuna seconda voce.
- Video 4K da vera sorgente ancora in esecuzione nella stessa pipeline, **non** dichiarato finito/QA fino a checksum e decodifica veri.

**Consegna e pubblicazione:** i file MP4/ZIP veri sono stati materializzati nella conversazione ChatGPT; GitHub conserva sorgenti di regia, codice, hashes, QA e artifact render (original HD `14738217248`), ma **non** URL pubblici di sito. Originale Cinema e V348 approvato intatti, V349 in review intatto. Il video V350 non è pubblicato, non è Gold né idoneità territoriale commerciale verificata. In ogni ciclo successivo **passare al prossimo slot** senza rifare questa variante.

**Automazione:** l'automazione ArtVision 4×1 ID `6adca191603c8191a90d5190901cd034` ora usa `docs/ARTVISION_HANDOFF_PRODUZIONE_ORARIA_20261122.md` con frequenza oraria preesistente; `La Storia Rivive` e ricerca restano separate. Un ciclo orario non garantisce MP4 se i gate bloccano la coda.

## Approvazione artistica OWNER — 22 novembre 2026
L'utente ha visionato il nuovo **The Golden Stairs — Critico d'Arte Standard V350** e risposto **«Bello approvato»**. Stato aggiornato: **APPROVED_BY_OWNER** per il film narrato nelle versioni Full HD e Android consegnate in chat; i due MP4, il copione, la voce Marco Romeo, le cover e il mix musicale vanno preservati **senza modifiche**. Non ricreare questo slot nei cicli orari; passa direttamente al prossimo video nuovo della lista, consultando il checkpoint di produzione.

L'approvazione artistica **non è pubblicazione**, non certifica diritti commerciali territoriali e non sostituisce la verifica tecnica separata dell'eventuale 4K ancora da completare. Nessuna nuova generazione vocale, nessuna nuova spesa o rendering ripetuto per aggiornare lo stato.
