# ArtVision — editoria fotografica beta 0.1 (27/11/2026)

Stato: sperimentale, modificabile, non autorizza pubblicazione/programmazione. Ramo indipendente: nessun cambio a Cinema, Critico, master, copertine o code video. Le direttive owner più recenti in AGENTS.md e docs/REGOLE_ATTIVE.md prevalgono. In particolare mantenere il blocco pubblicazione autonoma del 26/11/2026.

## Rubriche approvate dall'owner
- L'arte nascosta: dettaglio rivelatore, simboli documentati, distinguere interpretazione da fatto.
- Capolavori dimenticati: opera autentica poco conosciuta, selezionata per valore artistico.
- La storia dietro il quadro: racconto specifico, verificabile, naturale.
- Mostre virtuali: sequenza tematica curata; numero di opere variabile.
- Dentro il capolavoro: dettagli in alta definizione, composizione, luce, pennellate.
Escludere quiz. Evitare titoli sensazionalistici, domande artificiali e grafiche invasive. Identità museale elegante, adattabile.

## Flusso curatoriale
1. Partire dal registro data/archivio-generale/opere.json, dossier e fonti dei video già verificati, deduplicando per opera ed esemplare. Un video finito non prova di per sé i diritti fotografici.
2. Recuperare il file pittorico originale ad alta risoluzione, non screenshot o frame video, insieme a URL, autore, titolo, data, fonte, licenza e SHA256. Riutilizzare prove già disponibili; controllare che riproduzione, ritaglio, uso commerciale e piattaforme previste siano coperti. Se dubbio, HOLD_RIGHTS; non rifare ricerca integrale se le prove sono sufficienti.
3. Osservare l'opera intera prima di selezionare: soggetti, gesti, sguardi, luce, relazioni, spazi negativi. Confrontare inquadrature alternative e scegliere soltanto quelle che funzionano come poster autonomi. Nessuna quantità minima o massima obbligatoria: una sola se basta, più solo se ciascuna ha un valore visivo/editoriale distinto. Non trasformare ogni scena del Reel in una fotografia.
4. Ritagliare direttamente dalla fonte con coordinate registrate e mantenere le proporzioni. Scegliere rapporto nativo, 4:5, 1:1 o altro formato in funzione della composizione; non forzare un formato verticale. Per opere intere preservare tutti i bordi. Evitare tagli involontari di mani, volti, elementi essenziali, ingrandimenti privi di dettaglio, deformazioni, filtri invasivi, ricostruzione AI e ritocchi che cambiano la pittura. Etichettare i dettagli come tali. Non inventare risoluzione nativa.
5. Esportare JPEG di qualità elevata con gestione colore sRGB, master sorgente intatto; mantenere dettaglio nativo e derivato social separati se necessario. Valutare le immagini singolarmente e come sequenza, in anteprima mobile, confrontandole con la fonte. Il controllo tecnico non sostituisce il giudizio artistico.
6. Preparare testo italiano originale, titolo dell'opera e autore corretti, contesto e crediti verificabili, eventuali hashtag pertinenti, descrizione accessibile. Separare interpretazione e dati storici. Non duplicare descrizione del video senza adattamento.
7. Salvare pacchetto di bozza: immagini, manifest con ID opera/asset, coordinate, hash, rubriche, fonti e diritti, testo, esito QA tecnico e curatoriale, versione politica e stato. Scartare o rivedere solo la variante carente; non cancellare master.
8. Proporre calendario privato: riferimento iniziale tre Reel (flusso esistente) e fino a tre post fotografici quotidiani quando la qualità lo consente; Storie opzionali e da verificare. Distanziamento e alternanza di opere e rubriche, nessun recupero forzato. Nessuna pubblicazione o programmazione senza richiesta esplicita dell'owner, preflight specifico e conferma di esito. Non creare cron.
9. Dopo dati reali sufficienti, confrontare per rubrica copertura, interazioni, condivisioni, salvataggi quando disponibili, follower e qualità percepita; normalizzare per copertura e distinguere formati. Proporre miglioramenti, non imporre soglie arbitrarie. Revisione iniziale circa 30 giorni dall'avvio effettivo.

## Evoluzione e reversibilità
La configurazione beta è separata e versionata; nuove rubriche, frequenza, stili e formati sono modificabili senza migrazione distruttiva. Ogni revisione conserva manifest e versione precedente. Nessuna modifica alle impostazioni video. Produzione privata e collaudo prima dell'integrazione. Nessun costo nuovo o credenziale in chiaro. Repository pubblico: non caricare asset privati, licenze riservate o dati sensibili.

## Prossimi collaudi
Selezionare opere archiviate di complessità diversa (ritratto, scena complessa, paesaggio), verificare asset originali e licenze, produrre immagini e testi reali, creare anteprime e compararle. Testare deduplica, qualità, blocchi e readback del calendario prima di qualsiasi scrittura social autorizzata. Nessun esito PASS dichiarato prima dei test.
