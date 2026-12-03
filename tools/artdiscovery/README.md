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