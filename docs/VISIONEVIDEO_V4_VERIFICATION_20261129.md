# VisioneVideo V4 — verifica integrata, 29/11/2026
Stato: collaudo locale reale su codice GitHub identificato da git blob SHA, fixture sintetiche. Non CI, non collaudo video, non autorizzazione di produzione.
## Risultati
- Prima dei fix: 11/13 test integrati PASS; due FAIL su contenitori JSON malformati {} (ledger e observations) interpretati come vuoti.
- Fix: contextual_feedback_v1.evaluate richiede lista; benchmark_context_v1.context richiede lista di observations. Commit 72df891aea28ed0f6211f864b8d7145e6cdf6795 e 9373fe04aa5a424b8b179c5d89827cbd02e39ad4.
- Dopo fix: 13/13 test integrati PASS. Test salvati commit 6ba70de38e1eadf156c3f5ff97a115567ceb868d.
- Rieseguita l'intera suite V4 locale: 34/34 PASS (15 memoria, 6 benchmark, 13 shadow). Comando PYTHONPATH=src python -m unittest discover -s tests -v nella sandbox contenente solo i tre moduli e i tre test V4; non suite intera repository.
- Blob verificati: memoria 588297c5ddd06be471bd691292fb05c82513d2d7; benchmark aabc386228bf633fda93d85da2c9dd3fc41759f4; shadow aa3330abfb683e1cdc89eb73b62b872709828828; test memoria da9db4d8a9b6a8afe75dc1f44238846b16aeb08f; test benchmark 2acd1f370d1fcc61f8022c434fc6a46ad9907e4e; test shadow 6e780337a02ee63896fea4e81bc3d1aa1ed592e8.
## Divergenza main
Al controllo iniziale: main 6579a8c0cbe03de7af69d5d8ac40d9eeedfaabb7; merge base 77aea8b570c741b3555981e3b8a32f09cd23219b; ramo V4 +9/-7. Tutti i 9 file V4 iniziali erano aggiunte. Confronto delle 20 fonti indicizzate con main: 19 uguali, una modificata: docs/FACEBOOK_REELS_PUBLICATION_GATE_V3_20261129.md da a2a4a52bc19683eb09b5067831aee3c18005cbb4 a 4bb2544cebef05b7fb2cd3742c37c57c8692a2c7. Aggiunte senza rimozioni: nuovo gate Meta automatico, correzioni proporzionate a Reel già pubblicati, audit parziale. Nessun aggiornamento cieco dell'hash V4: conservare snapshot fino a riconciliazione verificata.
Nuovo modulo main tools/meta_reels_gate_v3.py (blob b2bf0bda32985e18f6ae7c0256f57b367b33dd31) con manifest_gate, finish_gate, calendar_gate, post_gate; test e workflow offline presenti. Il documento riporta test e run, non rieseguiti né verificati direttamente in questa fase. Riutilizzarlo invece di duplicarlo. Nessuna autorizzazione automatica; difetti lievi non giustificano remake o reupload; problemi materiali e diritti restano prioritari.
## Blocchi prima di integrazione
- Riconciliare main e indice V4 in ambiente isolato; rivedere nuove fonti e verificare eventuali cambiamenti intervenuti dopo questo audit.
- Autenticazione delle approvazioni e ledger persistente non ancora implementati.
- ID canonici video/versioni e mapping formati reali da verificare.
- Verificare su dossier e file video reali, senza modifiche, non soltanto fixture sintetiche.
- P09 nomi pubblici/hashtag ancora in review.
- Nessun cron, POST Meta, scraping, spesa o modifica main autorizzati/effettuati qui.
