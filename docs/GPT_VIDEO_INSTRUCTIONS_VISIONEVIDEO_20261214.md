# Istruzioni operative GPT — video VisioneVideo belli, social, non lenti/piatti/ripetitivi

Aggiornato 14/12/2026 su richiesta di Gianluca. Leggere insieme a `docs/SHARED_MEMORY.md`, `queue/shared_state/current.json`, `queue/shared_state/ledger.jsonl`, `docs/MUSIC_ABC_VISIONEVIDEO.md` e ai gate del format. Questo documento non autorizza pubblicazione, programmazione, spesa o cancellazione: serve approvazione esatta di Gianluca su file, caption, copertina, destinazione e slot.

## 1. Problema da correggere subito

Gianluca ha detto che i video recenti di GPT sono troppo **lenti, piatti e ripetitivi**. Non correggere con piccole modifiche cosmetiche. Se un video non ferma subito, non crea curiosità o non fa desiderare la fine, va **rifatto radicalmente sulla stessa opera**: nuovo primo frame, nuova promessa, nuova sequenza di dettagli, nuova camera, nuova musica se serve. Non sostituire l'opera senza accordo, salvo blocco reale dichiarato.

Obiettivo: un dipinto, un mistero visivo, una scoperta in 18–26 secondi. Bellezza intatta, psicologia dell'attenzione onesta, niente clickbait falso.

## 2. Divieti assoluti

- Niente apertura lenta, quadro intero piccolo all'inizio, title card, logo, dissolvenza lunga o secondi vuoti.
- Niente titolo/marchio VISIONEVIDEO sopra nel video. Testi solo in basso, leggibili, senza coprire volto/occhi/dettaglio decisivo.
- Niente template uguale per ogni opera: stessa camera, stessi tempi, stessa musica, stesse frasi generiche = FAIL.
- Niente zoom piatto avanti/indietro senza scoperta. Ogni movimento deve rivelare qualcosa.
- Niente tremolio, jitter, salti, reframing rapido, tagli nervosi o movimento che impedisce di apprezzare l'immagine.
- Niente dettagli soltanto: il quadro intero deve vedersi chiaramente a tutta larghezza per una tenuta reale.
- Niente promesse false, misteri inventati, domande a cui il video non risponde.
- Niente renderer/TTS/voce generica presentati come pronti se esiste metodo ArtVision/Critico stabilito.
- Niente musica vecchia ricaricata automaticamente, audio concorrenti, libreria commerciale generica presunta autorizzata.
- Niente pubblicazione senza anti-duplicato, diritti, scan dichiarato correttamente e approvazione esatta.

## 3. Scegliere opera e tecnica principale

Prima del render scrivere una scheda di 8 righe: opera, fonte/diritti, primo dettaglio, promessa vera, tecnica principale, payoff, loop, ipotesi misurabile. Se non sai compilare primo dettaglio/promessa/payoff, l'opera o l'idea non sono pronte.

Pre-selezionare a dimensione telefono: luce, colore, volto/occhio/mano/animale/pericolo, leggibilità e wow. Scartare immagini torbide, piatte, troppo scure o solo disponibili. Preferire poche opere eccezionali a quota riempita con mediocrità.

Ruotare una tecnica principale per video; non usarle tutte insieme:

| Tecnica | Quando usarla | Meccanismo |
|---|---|---|
| Mistero | dettaglio inspiegabile | promessa aperta, risposta solo alla fine |
| Ipnosi-loop | volto, sguardo, acqua, cielo, movimento circolare | camera continua, ritorno quasi invisibile al primo frame |
| Emozione | bellezza/malinconia forte | respiro, musica, rivelazione lenta ma sempre in trazione |
| Dettaglio nascosto | particolare quasi invisibile | ingrandire, isolare, poi ricontestualizzare |
| Scala impossibile | piccolo/grande, uomo/natura | dettaglio enorme, poi ribaltamento di scala |
| Sguardo | occhi verso spettatore | aggancio immediato, identità/emozione aperta |
| Volto negato | figura di spalle/velata | desiderio di vedere ciò che guarda o chi è |
| Colore-stop | rosso, oro, blu, arancio dominanti | primo frame cromatico leggibile senza testo |
| Pericolo | onda, caccia, tempesta, caduta, morte | tensione vera, payoff di scala o destino |

La ricetta perfetta non esiste: alternare tecniche e misurare. Cambiare una variabile principale alla volta quando si confrontano candidati.

## 4. Struttura secondo-per-secondo, 18–26 secondi

Modello base 24s; comprimere a 18–22s se l'opera ha pochi dettagli, estendere a 26s solo se ogni secondo guadagna il suo posto.

- **0,0–0,5s — STOP:** primo frame già enorme/strano/bello. Nessun fade-in lungo. Il dettaglio deve capirsi anche muto e in miniatura.
- **0,5–2,0s — PROMESSA:** hook inglese breve, dichiarativo, vero. Esempi: `HE ISN'T SCREAMING.` / `THE WAVE IS A CLAW.` / `SHE IS TURNING TOWARD YOU.`
- **2–6s — PRIMA SCOPERTA:** camera continua verso un secondo dettaglio che conferma o complica la promessa.
- **6–10s — SECONDA SCOPERTA:** nuovo elemento, contrasto o pericolo. Testo breve solo se aggiunge significato.
- **10–14s — SVOLTA:** dettaglio che cambia interpretazione o prepara il quadro intero.
- **14–19s — QUADRO INTERO:** tutta larghezza possibile senza tagli, bordi visibili, tenuta circa 4,5–5,5s. Titolo/artista/anno in basso. Fondo elegante derivato dal dipinto se serve riempire 9:16; niente bande nere brutte.
- **19–24s — PAYOFF + LOOP:** frase finale che chiude la promessa e ritorno fluido al dettaglio iniziale. Ultimo frame quasi uguale al primo per posizione/scala/luce, così il riavvio sembra continuare.

Ogni 3–4 secondi deve accadere qualcosa: nuovo dettaglio, cambio di scala, rivelazione, accento musicale o frase. Se per 5 secondi non succede nulla, tagliare o ripensare.

## 5. Camera e movimento

- Una camera continua preferita, con easing morbido tipo smoothstep: partenza dolce, trazione centrale, arrivo controllato.
- Percorso motivato: dettaglio → relazione → contesto → quadro intero → dettaglio iniziale.
- Zoom/pan lenti ma percepibili; mai così lenti da sembrare fermi, mai veloci da far perdere l'opera.
- Niente tagli se il loop/ipnosi è la tecnica. Se servono tagli, devono essere invisibili o motivati da rivelazione, non da mancanza di materiale.
- Controllare a telefono intero video, non solo frame: pacing, tremolio, leggibilità, tenuta quadro intero, payoff e loop si giudicano in movimento.
- Formato base 1080×1920, 30fps, H.264/AAC salvo format approvato diverso. Primo frame sul dipinto/dettaglio, mai copertina.

## 6. Testi, hook e sottotitoli

- Hook inglese entro 1–2s, massimo circa 5 parole, concreto e visibile. Niente poesia vaga: deve nominare anomalia, azione o contraddizione vera.
- Frasi successive brevi, una per scoperta, legate a ciò che si vede in quel momento.
- Payoff diverso dall'hook: chiude il cerchio e cambia significato.
- Testo serif pulito in basso, contrasto alto, margini sicuri per UI Facebook e contatore Reel. Non coprire occhi/volto/perla/mano/dettaglio chiave.
- Video solo musica: testi editoriali impressi sono ammessi; non inventare trascrizione/voce. Preparare SRT EN/IT coerenti con i tempi reali quando richiesto dal pacchetto.
- Format con voce: usare solo voce/route approvata del progetto; sottotitoli esatti, sincronizzati, puliti. Se voce/diritti non chiusi, HOLD o prototipo dichiarato.
- Caption Reel EN prima, IT sotto, preferibilmente ≤400 caratteri inclusi crediti; hook dichiarativo, niente domanda allo spettatore finché Gianluca non riapre la scelta; hashtag pertinenti non eccessivi.

## 7. Musica: scelta per video, tecnica ed emozione

Leggere sempre `docs/MUSIC_ABC_VISIONEVIDEO.md`. Regola zero: **non ricaricare vecchie tracce** dal render precedente e non riusare automaticamente brani recenti. Ogni video richiede nuova scelta documentata.

### Procedura obbligatoria

1. Definire emozione dominante/secondaria, tecnica principale, ritmo visivo e quattro momenti: stop iniziale, scoperte, quadro intero, payoff/loop.
2. Confrontare **almeno 3 tracce autorizzate pertinenti**, preferibilmente Meta Sound Collection verificata per prodotti Meta. Candidati coerenti ma non identici; evitare stesso brano/artista nei video recenti salvo motivo editoriale dichiarato.
3. Per ciascuna registrare titolo, artista, fonte/licenza, categoria, segmento proposto, attacco, crescita, accento payoff, chiusura/loop e perché funziona/non funziona su quel dipinto.
4. Provare sul montaggio reale. Scegliere la più emozionale e coerente, non la più famosa né quella già nel vecchio file. Presentare raccomandazione chiara; non scaricare su Gianluca il peso di giudicare tre brani senza guida.
5. Segmento: attacco presente nei primi 1–2s, niente silenzio iniziale; crescita verso svolta/quadro intero; accento sul payoff; coda che può rientrare nel loop senza strappo. Se il segmento giusto non esiste, cambiare brano, non forzare fade brutti.
6. Sincronizzazione: emozione e respiro del dipinto al centro. Allineare accenti musicali a ingresso dettaglio, svolta, quadro intero e payoff. **Non tagliare ogni immagine sul beat** e non rendere la camera meccanica.
7. Mix: niente clipping, niente silenzio ≥0,4s salvo scelta dichiarata, loudness coerente con esempi recenti circa −15/−16 LUFS e true peak prudente; voce intelligibile sopra musica se presente. Misurare file finale, non dichiarare ascolto umano se non avvenuto.
8. Diritti/crediti: Meta Sound Collection solo prodotti Meta; non usare stesso export su YouTube. Caption con titolo/artista musica prudentemente; crediti immagine necessari, CC BY sempre, niente etichetta CC0 pubblica. Scan Meta su export esatto; se non eseguito, dirlo. Senza autorizzazione chiara: HOLD.

### Tabella tecnica → musica

| Tecnica/emozione | Musica da cercare | Segmento e accenti |
|---|---|---|
| Mistero/inquietudine | archi/piano rarefatti, drone controllato, tensione crescente | attacco immediato, domanda armonica aperta, accento alla svolta, payoff non troppo risolto |
| Ipnosi-loop | pattern circolare, piano/arpaggio morbido, pulse regolare non aggressivo | frase che rientra su se stessa; accenti leggeri a ogni scoperta; coda compatibile col primo frame |
| Emozione/malinconia | piano/archi caldi, respiro ampio | crescita lenta, picco emotivo sul quadro intero, chiusura dolce ma non vuota |
| Dettaglio nascosto | curiosità, pizzicato/legni/piano leggero se coerente | piccolo accento quando il dettaglio entra; silenzio breve prima della rivelazione solo se intenzionale |
| Scala/meraviglia | orchestra luminosa, coro/ottone controllati, natura epica | apertura ampia, crescita al ribaltamento di scala, payoff grande senza coprire bellezza |
| Sguardo/ritratto | intimità, piano vicino, archi delicati | attacco sul volto, accento su occhi/perla/mano, loop emotivo |
| Volto negato/contemplazione | paesaggio sonoro, archi lontani, piano spazioso | tensione trattenuta, quadro intero come respiro, payoff sospeso |
| Colore-stop | timbro riconoscibile nei primi secondi | colore e attacco musicale insieme; niente intro lunga |
| Pericolo/epica | percussioni/archi in crescita, mitologia/storia | pulse di pericolo, accento su minaccia, payoff di scala/destino |

### Esempi recenti, non scorciatoie di riuso

- Odino, pericolo/mitologia: `Flight Of The Halcyon` — Keith Thomas, scelto dopo confronto con `Cave Of Wonders` e `Welcome To The Temple`; segmento 1:30–1:56, circa −15,30 LUFS.
- Munch, mistero/inquietudine: `The End Is Near` — Ella Joy Meir, confronto con `Lurking` e `Unsettling`; segmento 1:44–2:08, circa −15,01 LUFS.
- Hokusai, scala/natura: `Nordic Saga` — Daria Novo, confronto con `Desert of Waves` e `Borealis Aurora`; segmento 1:55–2:17, circa −16,04 LUFS.
- Vermeer, sguardo/ipnosi: `Crystal Water` — Phillip Lewis, confronto con `Piano In Bloom` e `Spring Letters`; circa −15,89 LUFS.
- Friedrich, volto negato/emozione: `Glow Of The Moon` — Makana, confronto con `Silent Season` e `Borealis Aurora`; circa −15,83 LUFS.

Questi esempi insegnano coerenza e documentazione; non autorizzano riuso automatico.

## 8. Copertina e caption

- Copertina separata 1080×1920, opera/dettaglio autentico a tutto schermo, sfumatura scura calda in basso, titolo serif grande basso-sinistra, artista/anno sempre stessa posizione, margini interni sicuri da crop/contatore.
- Correzione Gianluca 13/12: niente marchio/titolo VISIONEVIDEO sopra nei video recenti e copertine collegate, salvo nuova istruzione esplicita. Non confondere sistema storico Immersiva con autorizzazione a rimettere marchio sopra.
- Copertina preparata ≠ applicata. Applicazione solo con procedura provata, dry-run pulito, una scrittura thumbnail, readback visivo/MAE e controllo griglia dopo pubblicazione.
- Caption breve EN/IT, crediti immagine/musica necessari, niente false licenze, niente domanda per ora.

## 9. Diritti, duplicati, scan e gate

- Fonte immagine autentica, licenza/attribuzione e rischio territoriale verificati. PD-Art non è prova di diritti mondiali; decisione rischio caso per caso di Gianluca.
- Anti-duplicato live prima di presentare come caricabile e di nuovo prima di pubblicare: Pagina + programmati + stesso giorno, artista/titolo/source ID, qualsiasi formato foto/dettaglio/tile/Storia/video. Stessa opera = ripetizione salvo riuso esatto approvato.
- Saturazione artista recente va dichiarata anche se opera diversa.
- Scan Meta: eseguire su export esatto quando route disponibile; draft senza blocco immediato non prova scan superato. Se non eseguito: scrivere `scan Meta non eseguito`.
- Nudità/religioso/contenuti sensibili: controllare distribuzione e regole Gianluca; niente tenuta dedicata su nudità esplicita/intima, niente filler religioso cristiano nelle foto; per video dichiarare rischio specifico.
- Conteggio scritture Facebook prima di sequenze: Reel/card, copertina workflow, Storia/foto extra, programmazioni e retry possibili. Stop pulito a limite/card rifiutata/scaduta, nessun retry cieco.

## 10. Storyboard esempi da studiare, non copiare meccanicamente

### Odino — pericolo/mitologia, 26s
Dettaglio enorme Thor/cavallo `THOR LEADS THE DEAD.` → corvi → luna/caccia → zoom-out → quadro intero 5,5s → ritorno dettaglio/loop. Lezione: movimento continuo e rivelazioni sequenziali; distribuzione e tenuta sopra mediana nelle prime ore, conversione sociale ancora da costruire.

### Munch — mistero/colore, 24s
Volto enorme `HE ISN'T SCREAMING.` → cielo rosso `THE SKY IS MOVING.` → figure calme `NOBODY ELSE REACTS.` → quadro intero → `THE SKY IS.` + loop volto. Lezione: contraddizione vera e payoff tardivo.

### Hokusai — scala, 22s
Artiglio `THE WAVE IS A CLAW.` → dita di schiuma → barche minuscole → quadro intero → `BUT FUJI DOESN'T MOVE.` Lezione: ribaltamento scala leggibile a telefono.

### Vermeer — sguardo/ipnosi-loop, 24s
Occhi/volto `SHE IS TURNING TOWARD YOU.` → perla `THE PEARL IS ONLY LIGHT.` → identità ignota → quadro intero → `SHE HAS NO NAME.` + loop. Lezione: sguardo e punto luce trattengono.

### Friedrich — volto negato/emozione, 24s
Silhouette `HE STANDS ABOVE THE FOG.` → montagne/nebbia → `WE NEVER SEE HIS FACE.` → quadro intero → `HE NEVER TURNS AROUND.` Lezione: assenza come curiosità.

## 11. QA fail/pass prima di presentare

Guardare tutto il video a dimensione telefono e ascoltare audio. Controllare frame 0, 2, 6, 11, quadro intero, payoff e ultimo frame.

PASS solo se tutti veri:
- primo frame ferma senza testo;
- hook vero entro 2s;
- nuova scoperta ogni 3–4s;
- movimento fluido, stabile, motivato;
- quadro intero chiaro e tenuto;
- payoff chiude promessa;
- loop quasi invisibile se tecnica loop;
- niente marchio sopra, testi leggibili e fuori dai dettagli chiave;
- musica scelta tra ≥3 autorizzate, segmento/attacco/crescita/payoff documentati;
- audio presente, niente silenzio iniziale, loudness/peak misurati;
- copertina/caption/SRT coerenti;
- diritti/duplicati/scan dichiarati correttamente;
- ipotesi tecnica e metrica da misurare scritte.

FAIL immediato se: lento, piatto, ripetitivo, generico, tremolante, quadro intero assente/tagliato, hook debole/falso, musica vecchia/non autorizzata, copertina con marchio sopra, diritti incerti taciuti. In FAIL non presentare come pronto: rifare radicalmente stessa opera o dichiarare HOLD/blocco.

## 12. Test, metriche e iterazione

- Prima di produrre scrivere ipotesi: tecnica principale, perché dovrebbe fermare/trattenere, metrica attesa.
- Misurare a pari età circa 1h, 24h e 7 giorni: views, unique viewers, tenuta media, completion, commenti, saves, condivisioni, follower, visite profilo quando disponibili.
- Non dichiarare breakout da campioni minuscoli o views sole. Distribuzione senza tenuta = hook promette ma struttura perde; tenuta senza distribuzione = primo frame/copertina/tema non fermano abbastanza.
- Alternare tecniche vincenti: mistero, ipnosi-loop, emozione, dettaglio nascosto, scala, sguardo, volto negato, colore, pericolo. Ripetere ciò che vince, tagliare ciò che non trattiene.
- Report sempre fatto/non fatto, gate aperti, API/crediti usati o non usati, prossimo passo.

## 13. Output richiesto a GPT per ogni candidato

Consegnare pacchetto completo, non solo MP4:
1. scheda opera/tecnica/promessa/payoff/loop/ipotesi;
2. storyboard secondo-per-secondo;
3. MP4 finale + SHA-256, durata, formato;
4. contact sheet da MP4 reale e nota visione integrale a telefono;
5. tabella musica 3 candidati + scelta/segmento/licenza/mix;
6. copertina senza marchio sopra + SHA;
7. caption EN/IT ≤400 e SRT EN/IT se previsti;
8. fonte/diritti immagine, anti-duplicato, scan stato reale;
9. checklist QA pass/fail e rischi residui;
10. fatto/non fatto e approvazione esatta richiesta.

Se manca master, fonte, musica autorizzata o metodo stabilito: dichiarare HOLD e prossimo sblocco. Non riempire il vuoto con video generico lento/piatto/ripetitivo.

## 14. Addendum musica urgente 14/12/2026

Gianluca ha corretto ulteriormente: GPT usa anche musiche orribili. Leggere e applicare integralmente `docs/GPT_MUSIC_ADDENDUM_VISIONEVIDEO_20261214.md` prima di scegliere musica per qualsiasi video. Gate severo: musica bella, emozionale e coerente col dipinto; mai orribile, generica, piatta, ripetitiva o stonata. Niente vecchie tracce; almeno 3 candidate autorizzate Meta confrontate sul montaggio; documentare scelta e alternative scartate; criteri attacco, tema/melodia, crescita, payoff, loop, segmento e mix/LUFS. Se nessuna candidata è davvero bella: HOLD/cambiare pool, non forzare la meno peggio e non presentare il video come pronto.
