# Controlli separati dall'arte — QA / consegna
La macchina controlla caratteristiche **verificabili**; l'editor guarda/ascolta il film **reale**. Un PASS software non equivale a "bello" o "Gold".

## Prima del render
- Formato/slot e anti-duplicati, opera e fonte foto esatta, licenze; esistenza asset e relative impronte/hash; scelta musica registrata con licenza del master e note per social; autorizzazione e cap spesa API quando richiesta.
- Sceneggiatura/voice lock Critico, corrispondenza parole-dettaglio, principio e finale specifici, screenshot/anteprime di crop e cover; museo solo dopo prova sala/cornice/scala.
- Se manca una fonte, un diritto, una voce o una licenza, marcare **il blocco specifico**; non fare finta di avere tutto. Proseguire i lavori indipendenti.

## Dopo il render: prove sul file
1. Controllare MP4 con ffprobe (video/audio reali, codec, frame rate, durata, SAR/DAR, dimensioni); decodificare **integralmente** con ffmpeg `-xerror`.
2. Visionare **ogni scena e ogni raccordo** su frame estratti e a velocità normale: nessun ghosting, bande intermittenti, crop sbagliati, nero finale, zoom nausea, font fuori posto, figure mancanti o quadro deformato.
3. Apertura: campioni a 0/1/3/5/7 s + osservazione a tempo reale; sono **tempi di verifica**, non un obbligo a tagliare cinque volte.
4. Finale Critico: 12/7/5/3/1/0 s; ritorno fluido al quadro intero, intro/outro titolo/artista identici, voce conclusa, musica morbida, nero assente.
5. Voce: ascolto del WAV/MP3 isolato e dell'intero mix, timcode/ASR controllato, stessa registrazione nelle due varianti Critico; Cinema/Cromatica/Storia restano senza voce.
6. Musica: brano reale appropriato, provenienza/licenza, picchi e ducking, fade; Meta solo dove l'uso è autorizzato.
7. Risoluzione veritiera: 4K H264/AAC per Android quando sostenibile; 8K HEVC archivio solo se davvero prodotto dalla fonte originale adatta. Niente claim falsi.
8. Cover JPEG 9:16 e poster 4:5 quando previsto, SRT separato se utile, quattro post Facebook/IG/TikTok/YouTube **diversi** e non tecnici, fonti/diritti, EDL/timcode, scheda ricetta e report QA.
9. ZIP contenente file effettivi, CRC e SHA-256 verificati; link MP4 e ZIP controllati nella sessione Android possibile. **Accessibilità Android non provata da semplice esistenza locale.**
10. Video Library Studio privato: catalogo, player, cover, quattro post e download ZIP **verificati realmente**; mancando prova, `archive_sync_pending`. Import privato ≠ pubblicazione social.

## Stati distinti
`PLANNED` → `ASSETS_VERIFIED` → `RENDERED_NEEDS_REVIEW` → `TECH_QA_PASS` → `ART_REVIEW_PENDING` → `OWNER_APPROVED` → `DELIVERED` (e `ARCHIVE_SYNC_VERIFIED` indipendente). Una singola fase non implica automaticamente le successive. `BLOCKED` resta locale alla variante/risorsa. Mai dichiarare "finale" o Gold prima dell'effettiva review artistica e diritti.
