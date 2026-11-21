# ArtVision — Regia delle regole (indice corto)
Versione: 1.0 proposta 21/11/2026 | Stato: **CANDIDATE — non attiva finché non integrata**.
Questo è un **router**, non una nuova regia né una sostituzione delle direttive approvate. Non obbliga a leggere 170 norme per produrre un video.

## Procedura di lettura a richiesta
1. Leggere **questa pagina**, la richiesta attuale e `01_CORE.md` (circa 10 principi comuni).
2. Identificare ESATTAMENTE il formato e leggere **solo** la relativa scheda:
   - Critico d'arte narrato: `02_CRITICO.md`
   - Cinema / Solo Visione del quadro: `03_CINEMA.md`
   - Se variante Museum: **aggiungere** `04_MUSEUM.md` (non sostituisce il formato)
   - Reel Cromatica: `05_CROMATICA.md` (non è uno slot 4×1)
   - La Storia Rivive: `06_STORIA_RIVIVE.md` (mai importare le regole AI-restauro nei quadri)
   - Altri format: usare il loro protocollo approvato nel repo; non indovinare.
3. Preparare una `09_RUN_CARD.md` compilata con opera, formato, tesi/percorso, fonti, diritti, musica, rischi, regole applicate e **scelte artistiche libere**.
4. Per controllo/consegna: leggere `07_QA_DELIVERY.md`; per nuove richieste di cambiamento: `08_GOVERNANCE.md` e `10_CHANGE_TEMPLATE.md`.
5. Solo se un caso concreto lo richiede, aprire il documento sorgente indicato nella scheda. **Le fonti approvate NON vengono eliminate**.

## Quattro categorie, mai mischiarle
- **INVARIANTE / HARD GATE:** autenticità, diritti, identità format, no ghosting, approvazioni, no spese/pubblicazione implicite, tutela master, consegna reale.
- **PROFILO DI FORMATO:** presenza/assenza voce, grafica, struttura 4×1, Museum, titolo finale Critico.
- **SCELTA REGISTICA LIBERA:** durata, tagli, PIN, pause, movimenti, approccio emotivo; motivare sul dipinto e non trasformare esempi in quote.
- **CONTROLLO OPERATIVO:** ffprobe, decode, sincro, clip/crop, link Android, crediti e report; verificare sul FILE, non sulla promessa del programma.

## Precedenza
1. Sicurezza, legalità, licenze, onestà dei risultati e protezione degli originali.
2. Richiesta esplicita più recente del proprietario, per lo **specifico ambito**; non trasportarla agli altri format.
3. Direttiva owner **approvata** più recente nello stesso ambito, se realmente compatibile.
4. Contratto permanente V25, identità visiva e regole V54/55, standard di fonte e QA.
5. Documenti specifici del formato, poi ricette e materiale storico. Una semplice idea/test NON prevale mai su una direttiva approvata.
Se c'è conflitto non risolvibile: **non inventare una scelta**; registra `RULE_CONFLICT` e blocca solo l'operazione interessata, lavorando al resto.

## Riferimenti normativi da preservare
`../REGOLE_ATTIVE.md` · `../ARTVISION_CONTRATTO_PERMANENTE_V25.md` · `../ARTVISION_CRITICO_DARTE_V342_PROTOCOLLO.md` (leggere ADDENDUM) · `../ARTVISION_CRITICO_DARTE_V345_REGOLE_UNIVERSALI.md` · `../REGOLA_GLOBALE_V320_NATURALEZZA_AUTORIALE_20261110.md`.
Tutte le versioni storiche restano fonte di archivio; il testo più vecchio non sostituisce la direttiva owner successiva.

## Nota di attivazione
Questo ramo NON modifica renderer, automazioni, sito, API, playlist, voci o master. Per renderlo il punto d'ingresso degli agenti serve una integrazione futura verificata (per es. link iniziale in AGENTS.md o reader dedicato), **solo dopo revisione/merge**. Dire che è "in produzione" prima di questa verifica sarebbe falso.
