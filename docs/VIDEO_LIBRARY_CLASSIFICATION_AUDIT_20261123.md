# Video Library Studio — verifica categorie basata su evidenze (23 novembre 2026)

## Correzione archivio reale
Il registro `catalog/manage.json` in Cloudflare R2 è stato verificato e aggiornato senza toccare MP4, copertine, privacy o diritti.
- Inventario di lavoro: 817 chiavi uniche tra `catalog/manage.json` e `catalog/info.json`; 814 JSON editoriali in `catalog/editorial/` (conteggi differenti perché si riferiscono ad archivi differenti).
- 607 classificazioni ricavate da nomi espliciti e prefissi di serie; 86 ulteriori associate a formati chiaramente identificabili; 32 categorie Musica e visual recuperate dal registro storico `data/archivio-generale/catalogo_sito.csv`; 18 etichette legacy `Libri raccontati` normalizzate in `Libri narrati`.
- 6 nomi troppo vaghi sono **Da classificare**, senza simulare certezza.
- 22 versioni ArtVision protette sono rimaste **invariate** come da indicazione del proprietario.
- Ogni scrittura ha avuto backup R2, verifica pre-scrittura, rilettura e audit; zero differenze rilevate nel confronto dei campi classificati.

## Tracciabilità interna R2
- `catalog/audits/category-evidence-20261123-1909.json`
- `catalog/audits/category-evidence-second-pass-20261123-1909.json`
- `catalog/audits/category-music-historical-pass-20261123-1909.json`
- `catalog/audits/books-category-unification-20261123.json`
I backup correlati sono sotto `catalog/backups/manage-before-*`.

## Rischi e limiti
La classificazione da nome file e i generi del vecchio CSV sono **indizi**, non visione completa dei filmati, non QA o prova di licenza. Le 814 schede non sono tutte complete: la modifica delle categorie NON produce automaticamente copione, fonti, crediti, musica o quattro post pertinenti. I campi non conosciuti rimangono vuoti o da verificare. Le approvazioni e i diritti non sono stati modificati.

## Fix codice proposto in questa PR
La pagina del catalogo inserisce `Da classificare` come categoria predefinita per i video futuri, evitando che i video non identificati appaiano sotto `Altri progetti` come se quella fosse una certezza. Le frasi boilerplate dell'importer non vengono più usate come descrizioni fattuali. Le descrizioni curate e categorie salvate conservano priorità.

**Rilascio:** la modifica al sorgente è indipendente dall'aggiornamento R2 già effettuato. La Worker live comprende più moduli: il solo HTML di questo ramo non è un deployment Cloudflare. Non sovrascrivere i moduli live per applicare questa PR.


## Checkpoint successivo — riscontri e recupero documenti (23/11/2026)
- 6 categorie preesistenti incoerenti corrette con riferimento esplicito: cinque versioni restaurate SANDOW/ARROSEUR/CARMENCITA ora **Restauri storici / La Storia Rivive**; `GIULIANO_ANTICITERA_CINEMA_HD.mp4` ora **Documentari e curiosità / Documentari**. `catalog/audits/crosscategory-fix-20261123.json`, backup `catalog/backups/manage-before-crosscategory-correction-20261123.json`.
- 14 fascicoli privati realmente arricchiti con **45 campi** recuperati dagli allegati *già presenti* in `production/files/<video>/`: sette pacchetti Klimt/Hokusai/Turner/Wright con source e ricetta; altri sette con fonti, copioni, storyboard o regie (John Martin, Controluce, Bosch, Ofelia e Thomas Cole). Ogni scrittura ha backup e rilettura; nessuna dichiarazione di diritti verificati, QA artistico o pubblicazione. Audit `catalog/audits/original-evidence-seven-videos-20261123.json` e `catalog/audits/original-evidence-second-seven-videos-20261123.json`; backup `catalog/backups/editorial-before-original-source-recovery-20261123.json` e `catalog/backups/editorial-before-second-original-evidence-pass-20261123.json`.
- Totale interventi categoria: **725 assegnazioni + 18 normalizzazioni Libri narrati + 6 correzioni preesistenti = 749**. Il registro contiene 817 chiavi, inclusi 6 `Da classificare`, mentre 22 video non sono stati toccati come da istruzione owner. Tutti i dati nei gruppi espliciti sono stati riletti senza errori, ma la classificazione può ancora richiedere visione del filmato.
- **Non è ancora un catalogo editorialmente completo**: il controllo delle dimensioni mostra 814 fascicoli editoriali e 769 JSON sotto 500 byte, quindi molte informazioni autentiche restano da recuperare o ricercare. La grandezza non equivale di per sé a qualità/completamento.
- La PR #392 è stata integrata in `main` dopo sette workflow CI conclusi con successo. La pagina sorgente ora segnala `Da classificare` anziché attribuire automaticamente `Altri progetti`; il Worker live resta alla versione V41 con deploy datato 23/11/2026 ore 17:55 UTC: questa modifica di codice **non è stata pubblicata sul Worker** e richiede pipeline sicura multi-modulo, non copia HTML isolata.
- L'automazione esistente `Video Library · Sorveglianza e miglioramenti` è attiva ogni quattro ore, senza automazioni duplicate; i successivi cicli dovranno consultare gli audit e non ripetere scritture già verificate.
