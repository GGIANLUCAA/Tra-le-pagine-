# ArtVision Critico V349 — The Intrigue, James Ensor — nuova variante Critico Standard

**21 novembre 2026.** Owner: «Heart of the Andes V348 approvato; musica bella ma a tratti copre la voce, non cambiare quel video; evita lo stesso problema nei prossimi; produci un altro dalla lista». Il vecchio V348 non è stato rieditato; approvazione registrata in `queue/artvision_church_heart_andes_critico_v348_checkpoint.json`.

## Il nuovo video dalla lista owner 30
**Opera #11: James Ensor, The Intrigue (1890), KMSKA Anversa inventario 1856.** ATTENZIONE: l'opera aveva già un **Cinema Standard** realizzato e approvato; questa produzione è **il Critico Standard narrato mancante**, non un nuovo soggetto mai usato né un remake Cinema. Tutti i master Cinema preesistenti rimangono intatti. Fonte: https://kmska.be/en/masterpiece/the-intrigue .

Originale della fotografia Hugo Maertens, Art in Flanders, CC0, 5000×2990 px, 6.957.677 byte, SHA1 `59d004e140487fcbdf868b1d5eba0683e13b0d40`; SHA256 `160bd35ba1dc6ff99313f24061af140021a4f0181169c5496757e95e6780a0cc`. Wikimedia Commons ha risposto 429; anziché sacrificare la qualità, la pipeline ha scaricato l'esatto `ORIGINAL_ARTWORK.jpg` custodito nell'artifact della versione Cinema già approvata (run 43069776844, artifact 13877342168), ricontrollando dimensioni, byte e SHA. Non si tratta di un frame video o di un quadro rigenerato con IA.

**Ricerca:** museo KMSKA identifica il bersaglio dello scherno nell'uomo dal cilindro e lascia aperta l'interpretazione del rapporto fra i personaggi. La critica osserva visivamente il cappello, i gesti delle donne e le maschere; non sostiene un'unica trama storica.

## Voce e regia
Copione originale in italiano **129 parole**, 6 sequenze semantiche, 59,367s di video. Una sola registrazione **ElevenLabs eleven_v4 Marco Romeo**, **54,56 s**, SHA256 MP3 `b110a713cca9dc9d312bd830f4ae084a876ac96ac76aa16f396638a5f55de9e7`; reale allineamento API dei 6 paragrafi. Sintesi eseguita una volta in Actions run **44957118283**; artifact vocale **14728545970** riutilizzabile per ogni modifica video. Gli errori iniziali erano soltanto nei preflight, **prima** di utilizzare TTS. Nessun secondo POST o acquisto.

Audio di sottofondo: **Night on the Docks - Piano**, Kevin MacLeod, ISRC USUAN1100135, registrazione vera CC BY 4.0, SHA256 `d0c9319fe0e7e055f073ac81f52b56563bc151af823f7578374922788cf0e438`. Mix provvisorio in runner: musica a 0,05 (-26 dB), ma analisi indipendente mostra che era poco percepibile (-51,9 LUFS sui primi 59s), benché la voce fosse dominante (-17,0 LUFS). **Master finale Android consigliato**: stesso identico flusso VIDEO e stesso MP3 voce, musica con guadagno **0,26** (≈-37,6 LUFS, distanza voce-musica ≈20,6 LU), molto più naturale, senza coprire le consonanti, con fade-in/out. Nessun nuovo TTS e nessun cambio pittorico. La misura è tecnica, l'ascolto artistico owner rimane da confermare.

La regia usa maschere, gesti e protagonista come punti PIN propri dell'opera; **identico preset tipografico Critico V2** per «THE INTRIGUE / JAMES ENSOR» in inizio e ritorno finale al dipinto completo. Copertina 9:16 e 4:5, SRT esterno, sei cue di frase, quattro post distinti, riferimenti fonte/licenza e QA. Nessuna scena AI o museo inventato.

## Risultati
- Run principale `44957118283`: preflight PASS, one-voice PASS, master HD e master 4K PASS; HD 1080×1920 H264/AAC 30fps 59,3667s **215.242.303 byte**, SHA256 `e8eef91173bbe1a2b23ec62446c992a369637cd8a1b523ac0988fb4f8d6069a9`. Master 4K 2160×3840 original-source frame, **281.520.406 byte**, SHA256 `f69be3f561ba270cc351433d69fcf5c2bd6c3519804019aa9a5faa98f6f51e9c`.
- Android iniziale 720×1280 con video originale ricodificato e audio originale completo `d4902930ef8d4883982cc2a8836bcf4f7ee78f0aaf713d6d8b8796b89640591e`; **38.442.026 byte**.
- **Android finale con musica bilanciata** 720×1280, 59,3667s, 38.437.329 byte, SHA256 `eca7669d437b703adf40d6e1a7ccb23199669b5014c386ae2e6f0f414d1bcbe4`, FFmpeg full decode PASS, FFprobe H264/AAC PASS, ZIP con copertine/QA/social CRC PASS, ZIP SHA256 `1b331c6a933f09e0993c87a0196fa08a59325ef77117e9abe055702557e2b380`. Consegna fisica in questa chat; GitHub contiene codice, registri e artifact intermedi, non il file master finale remixato.
- Conversione ottimizzata 4K conservando identica voce e video in lavorazione run `44957872564`; aggiornare questo registro solo dopo verifica reale.
- Crediti ElevenLabs POST: contatore prima 3397, lettura immediata ancora 3397; lettura differita GET-only in esecuzione per rilevare il consumo senza nuove chiamate TTS.

**Stato:** nuova variante Critico Standard tecnicamente verificata, **revisione artistica owner PENDING**. Cinema originale e V348 approvato **non modificati**. Nessuna pubblicazione, nessuna licenza commerciale totale presunta, nessun Gold automatico, nessun Critico Museum dichiarato.

**Nuove regole mix obbligatorie:** `docs/REGOLE_ATTIVE.md` V349. Evitare sia musica che copre la voce sia musica silenziata senza motivo; misurare separatamente voce e letto musicale (mirare a circa 18–25 LU di differenza quando parlano), ascoltare su Android, musica con sviluppo più ampio solo quando il parlato tace. Conservare la registrazione vocale in caso di correzioni audiovisive.

## Addendum consegna definitiva 4K bilanciata
Il run di ottimizzazione separato `44957872564` è riuscito. File finale fisico **2160×3840, 30fps, H.264/AAC, 59,366667 secondi**, con il **medesimo flusso audio definitivo del master Android bilanciato**; nessun nuovo POST ElevenLabs. Dimensione **93.304.348 byte**, SHA256 `c9442ea6876b0947f5999fc09ed0b45118ae8d7c274c34ffc8a955ec57524e5e`. Verificata decodifica integrale FFmpeg -xerror, FFprobe risoluzione/audio, ZIP CRC interno/esterno. Pacchetto completo 4K SHA256 `d94e00c6cd55c0dd5ee8007268f6472785d93781431b465619f7ac580c4d025b` (copertine, copione, 4 post, timecode, SRT). I file definitivi sono nella conversazione di consegna, non sul repository, che conserva il checkpoint. Owner artistic review V349 ancora PENDING. Il precedente V348 rimane APPROVATO e INALTERATO.
