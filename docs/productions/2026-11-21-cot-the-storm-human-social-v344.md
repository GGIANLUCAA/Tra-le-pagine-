# ArtVision · The Storm · V344 Critico Social / vero Director's Cut

**Data:** 21 novembre 2026. **Genere:** Critico d'arte social narrato. **Opera:** Pierre-Auguste Cot, *The Storm* (1880), The Metropolitan Museum of Art, Met object 435997 / inv. 87.15.134.

## Feedback owner corretto
La V343 da 2:06 era percepita troppo lunga, letteraria e 'da intelligenza artificiale' per un quadro di soli due soggetti. Il finale era brusco e la regia ripetitiva. Owner chiede nuovo video reale, più breve, testo come scritto da persona, scena su misura, finale musicale armonico, identità grafica CRITICO V2 immutata, nessun modello universale da imporre ad altre opere.

## Nuova critica, scrittura e regia
- Copione italiano completamente **riscritto da zero: 114 parole, 638 caratteri**. Non usa un'introduzione da trailer né un finale filosofico. L'idea critica si concentra sul solo gesto ripararsi sotto il telo, la corsa che sembra un ballo, luce sul vestito e piede sospeso alla fine.
- Voce **ElevenLabs v4 Marco Romeo**, una sola nuova richiesta TTS a causa del cambiamento integrale del copione. Traccia unica originale **39,47 s**, timecode carattere per carattere; SHA-256: `26fb1f8127f28154e9b46ed269381228b86db572658d6628f9d4bc13e7`. Conservare e NON rigenerare per correggere regia.
- GitHub Actions run https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/44935628440 ; artifact `ARTVISION_COT_V344_SOCIAL_UNIQUE_VOICE`, ID **14719442574**.
- **Consumo effettivo, rilevato con controllo differito in sola lettura:** 2.202 crediti già usati prima, **2.457 dopo**; **255 crediti addebitati per l'unica nuova voce V344**, **37.543 residui**. La prima lettura immediata indicava ancora 0: il provider ha contabilizzato in ritardo. GitHub run GET-only https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/44935963687 (nessuna nuova sintesi).
- Video **43,86 s** a 30 fps, 8 passaggi visivi, shot minimo **3,82 s**, nessuno dei microtagli che avevano causato artefatti. Fonte autentica Met SHA `a7423d26059451c1eb6b9879794755db8447956b887f6e4608e54fc19184de3c`, fotografia 2490×3722; nessuna immagine AI o composizione alterata.
- La prima immagine mostra subito i personaggi del dipinto; titoli inglesi + autore in sovrimpressione leggera per pochi secondi; **copertina V2 IDENTICA alla versione dello stesso quadro**, usata separatamente dall'MP4.
- Inquadrature su telo, mani, piedi, opera intera, luce sul vestito, avvicinamento, ultimo piede sospeso; dopo la frase finale la camera torna al quadro completo per quasi 4 secondi, mentre la musica scende morbidamente.
- Musica: esatta registrazione già verificata `Immersed` di Kevin MacLeod, CC BY 4.0, SHA `870fa4f642816b2207cf74e48c36cbbbd147df99be24f08f29aa26ac0597a44b`. Mix misurato **−17,9 LUFS**.

## File prodotti e QA
Sono stati fisicamente creati nel **container della conversazione**, NON caricati nel GitHub repository, i file:
- `THE_STORM_CRITICO_SOCIAL_V344_ANDROID.mp4` — 720×1280, H.264/AAC, 30 fps, ~2,45 MB, SHA `f1212af8f4bc1ed3784d5d52a9f714f2f720652a1583c4e9bfea0960442c5144`;
- `THE_STORM_CRITICO_SOCIAL_V344_FULLHD.mp4` — 1080×1920, H.264/AAC, ~37,1 MB, SHA `c5aaab7cb94b163d1dd49c58c2f1ce371f72f121534f75c2c028a9f3368783aa`;
- cover Critico V2 e Instagram 4:5, script, SRT separato senza burn-in, 4 post differenti, crediti, regia timecode JSON, QA JSON, ZIP Android e ZIP completo.

**QA:** FFprobe e decodifica FFmpeg integrale per entrambi i video PASS, immagini estratte a 0/1/3/5/7 s, campioni scene e finale e contact sheet controllati, no full-frame black last frame, ZIP CRC PASS. Ultimo shot 3,82 s; no ghosting. Rimane `TECH_QA_PASS_OWNER_ARTISTIC_REVIEW_PENDING`, non Gold, non pubblicato. Vecchio V343 intatto.

## Lezioni permanenti per nuove produzioni
V344 in `AGENTS.md` e `docs/REGOLE_ATTIVE.md`: durata secondo complessità, numero soggetti e interpretazioni effettive; testo umano e finale concreto, pausa musicale; scena/opera non serializzata; stesso design iniziale V2 e cover; ElevenLabs owner per nuovi Critici con tracciamento consumo e no ripetizioni; obbligo video + cover + testi + ZIP e niente pubblicazione prima di approvazione.

**Non trasformare i numeri 114 parole / 8 shot / 44 s in un nuovo template.**
