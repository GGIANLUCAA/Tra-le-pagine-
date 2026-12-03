# ArtDiscovery V1 — pilot isolato (03/12/2026)

Scopo: ricerca autonoma di opere autentiche per soggetto/atmosfera, scoperta indipendente dalla licenza; solo riferimenti per opere senza permessi di acquisizione verificati. Nessun upload, nuovo cron, spesa o pubblicazione. Non modifica estrattore foto, ArtMotion, ArtVision, sito o master. Non salvare immagini o token nel repo pubblico.

Fonti iniziali: API ufficiali Chicago e Cleveland. Ricerca per dieci famiglie; i termini di ricerca non sono tag visivi verificati. CLIP locale opzionale (pesi da Hugging Face), tag multipli e margini non calibrati, non probabilità né punteggi social empirici. Hash esatto e aHash per possibili duplicati intra-run. I margini CLIP non misurano il gusto umano: prossimo stadio confronto con LAION Aesthetics e revisione su campione stratificato, senza penalizzare surrealismo/assurdo. Nessuna classifica 0–100 finché non calibrata.

Esecuzione locale (Python 3.11+):
```sh
python -m unittest discover -s tools/artdiscovery -p 'test_*.py'
python tools/artdiscovery/pilot.py --genres surreale assurdo bambini donne anziani --limit 3 --out /tmp/artdiscovery.json
pip install pillow torch transformers
python tools/artdiscovery/pilot.py --genres surreale assurdo bambini donne anziani --limit 3 --vision --max-images 20 --out /tmp/artdiscovery-vision.json
```

Stadi successivi: valutazione estetica dedicata + confronto umano, ricerca semantica per categoria, quote equilibrate, checkpoint/dedup persistente, benchmark CPU e banda, storage privato, schede sito, analisi social read-only. Prima di attivare servizi o cron verificare risorse indipendenti. Apprendimento social: rispettare allowlist e esclusione LEGACY del 30/11, niente deduzioni strategiche prima del campione minimo; distinguere statici e reel, piattaforma, età del post, reach, promozione, salvataggi e condivisioni; mantenere esplorazione. Gate diritti/pubblicazione separato e invariato.
## ArtDiscovery V2

Il catalogo usa Chicago, Cleveland, Met, Wikimedia Commons, Openverse, Library of Congress e Victoria and Albert Museum.
Openverse, Library of Congress e Victoria and Albert Museum alimentano i riferimenti; servono prove sull'asset
originale prima di acquisirne l'immagine. Un ciclo riprendibile può essere lanciato
con database e anteprime in una directory privata e persistente.

```sh
python tools/artdiscovery/archive_v2.py --resume --rounds 2 --limit 8 --max-images 150 --vision \
  --db /srv/artdiscovery/catalog.db --out /srv/artdiscovery/report.json \
  --preview-dir /srv/artdiscovery/previews
python tools/artdiscovery/private_gallery.py --report /srv/artdiscovery/report.json \
  --preview-dir /srv/artdiscovery/previews --out /srv/artdiscovery/gallery.html
```

Per una vista delle sole immagini approvate, passare `--approved-only --reviews /percorso/privato/reviews.json`.
Il JSON indicizza per ID opera le chiavi `decision` (valore `approved`), `preview_sha256`,
`reviewer`, `rights_ref` e, facoltativamente, `artistic_rating` (intero 1–5).
Le anteprime devono restare su un'origine riservata. La galleria verifica dimensione
e SHA delle anteprime e permette filtri per fonte, tag visivo, punteggio e revisione.

La classifica artistica confronta almeno cinque opere per genere. Per entrare nella
classifica servono sia una ricerca pertinente sia un tag visivo concordante. Le
corrispondenze con un solo segnale alimentano l’esplorazione. La classifica combina estetica
LAION (45%), composizione (20%), originalità visiva (20%) ed emozione (15%).
Le quote sono un'ipotesi editoriale. Il report della galleria misura l'accordo
sulle coppie quando esistono recensioni umane, senza attribuire voti in automatico.

`social.py` elabora il benchmark storico dal repository e, facoltativamente, un
export privato dei propri contenuti. Quest'ultimo contiene ID nativo, piattaforma,
formato, data pubblicazione e osservazione con fuso orario, stato legacy e promozione,
reach, condivisioni e salvataggi disponibili. Sono ammessi solo ID con evidenza
nell'allowlist del progetto. Ne risultano confronti descrittivi a pari età e formato,
con condivisioni e salvataggi per 1.000 account raggiunti.

`r2_archive.py` produce per impostazione predefinita un piano con checksum dei file.
L'applicazione usa la destinazione autorizzata del progetto con prefisso ArtDiscovery,
budget per ciclo e lettura di ritorno. Il collaudo GitHub esegue il piano a secco e
carica report di sola evidenza, senza JPEG. Il conteggio delle immagini verificate
distingue il benchmark da 100 dalla semplice esecuzione del job.

`run_cycle.py --state-dir /srv/artdiscovery` riunisce i passaggi in un ciclo con
lock per directory. I cicli successivi riutilizzano catalogo e anteprime. La
galleria privata e il report social vengono rigenerati prima dell'eventuale
trasferimento R2. `--site-build /percorso/nuova-galleria` prepara una directory
statica autonoma con le sole immagini approvate e i rispettivi byte verificati.
Il runner può usare `owner-metrics.json` e `reviews.json` nella directory di stato.
Il comando non effettua il deploy e in assenza di `--apply-r2` produce un piano a secco.


Durante la ripresa, le anteprime mancanti o con checksum errato vengono ricostruite
entro il budget del ciclo solo quando i byte della fonte corrispondono all'analisi
salvata. Il report conta i JPEG verificati e quelli indisponibili. Il piano R2
prosegue con i JPEG disponibili e ricontrolla i checksum prima del trasferimento.

Per preparare il lotto privato di prova da un report V2 già disponibile:

```sh
python tools/artdiscovery/originals_plan.py --report /srv/artdiscovery/report.json \
  --out /srv/artdiscovery/originals-plan.json
```

Il piano seleziona fino a 100 URL ad alta risoluzione indicati dal Met, con
evidenza Open Access per ogni record. Le opere già analizzate hanno precedenza.
Lo SHA-256 del report è incluso per la tracciabilità. I campi SHA-256 delle
immagini restano vuoti fino alla verifica dei file effettivi. Il comando è offline.
