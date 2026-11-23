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
