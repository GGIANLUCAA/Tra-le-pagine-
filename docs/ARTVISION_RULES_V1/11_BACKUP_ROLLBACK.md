# Snapshot / backup e ripristino
Snapshot creato **prima della riorganizzazione** il 21/11/2026:
- Repository: `GGIANLUCAA/Tra-le-pagine-`
- Commit main **a9c3276a0ca569257e3acadd5da3bf1e1db0be23**
- Ramo di backup IMMUTABILE da preservare: `backup/artvision-rules-pre-modular-20261121`
- Ramo di lavoro proposto: `feature/artvision-modular-rules-20261121`
- Il ramo di backup punta alla fotografia **dell'intero repository**, non solo dei documenti.
- Il regolamento master di 170 regole e il TXT V342 sono mantenuti inoltre in un archivio ZIP consegnato in chat.

## Ripristino senza distruzione
**Finché il PR non è unito:** nessun rollback necessario: main e produzione sono invariati; basta chiudere il PR o non integrarlo.
**Dopo eventuale merge:** identificare il/i commit che hanno introdotto il router e fare **revert selettivo di quei commit** (oppure una PR che rimuove solo i documenti e la riga di integrazione), evitando `git reset --hard` su main: le automazioni potrebbero aver prodotto commit validi nel frattempo.
**Per confronto** il commit di backup è una fonte immutabile; aprire `https://github.com/GGIANLUCAA/Tra-le-pagine-/tree/a9c3276a0ca569257e3acadd5da3bf1e1db0be23`.
Non cancellare branch backup, master audio/video, issue o produzioni successive. Un semplice revert dei documenti NON ripristina asset esterni, API, sito o servizi: quelli richiedono procedure indipendenti.

## Validazione prima dell'attivazione
- Nessun file esistente riscritto nel PR.
- Nessun master/runner/segreto/workflow cambiato.
- I formati restano distinti, gli override V343/V345 sono rispettati.
- Due prove campione: un Critico nuovo e un Cinema senza voce; verifica che ciascuno legga solo i moduli pertinenti.
- Solo dopo approvazione owner, aggiungere un link all'indice in AGENTS.md e testare che il runner lo recuperi; **non attivare modifiche massive**.
