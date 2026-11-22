# ArtVision · ciclo ricerca e produzione — 22 novembre 2026, 17:36 Europe/Rome

## Stato verificato sul repository main
- Registro `data/archivio-generale/opere.json` generato 2026-11-22T16:34:12Z: **103 opere**, **153 slot con render documentato**, **159 slot senza render documentato**, **592 elementi sito** (581 Cloudflare, 11 indisponibili), **27 opere 4×1 complete per evidenza documentale**. Questi numeri non certificano playback, diritti o nuove consegne.
- Riletti `docs/REGOLE_ATTIVE.md` (V357 recupero fonti e V356 titoli safe zone), `research/artvision_future_works_index_v1_20261107.json`, `research/caravaggio_tre_opere_laiche_20261107.md`, `research/artvision_owner_selected_30_future_20261109.json`, `queue/artvision_owner_30_fast_quality_lane_20261109.json`, dossier Dadd e Repin, checkpoint precedente del 20/11.
- I tre Caravaggio laici hanno schede museo e fotografie candidate, ma **nessun file originale verificato qui con SHA256, pixel e permesso commerciale/territoriale**. Per Bacco e Medusa permangono i controlli art. 107–108 per i beni Uffizi.
- **Dadd**, Tate T00598: identità supportata da archivio Tate, ma immagine HD/licenza commerciale non risolte; il dataset Tate CC0 **esclude le fotografie**. La fonte Commons 1127×1471 px non è un master adeguato per zoom 4K. Non ripetere la ricerca dell'identità; risolvere invece i diritti e i byte del file.
- **Repin, Sadko**: Russian Museum 1876, 322,5×230 cm, pagina primaria identificata, **inventario non verificato**, immagine originale e licenza esatta non verificate.
- Registro e dossier indicano precedenti lavori su Dadd/Repin: non trattare i due come nuove opere EXTRA senza un controllo di esemplare/variante e degli artifact.

## Decisione di produzione
**Nessun nuovo Cinema Standard renderizzato in questo ciclo.** Mancano prove contemporanee di un accoppiamento sorgente HD (byte + SHA256 + pixel + licenza esatta) e brano V330 con licenza commerciale multipiattaforma, più lock concorrente e controllo degli artifact live. Non è corretto lanciare un render che possa duplicare l'altro produttore o inventare una consegna. La mera presenza nella shortlist non costituisce prova di READY.

## Handoff operativo
1. Priorità: risolvere su una **nuova opera/variante realmente non prodotta** il download di una fotografia istituzionale Open Access, conservarne i byte e misurare SHA256/pixel, verificando licenza della fotografia e uso commerciale nei territori pertinenti. Non ritentare Segantini sugli endpoint Belvedere 403 / Wikimedia 429.
2. In parallelo scegliere un file musicale V330 concreto con URL originale, licenza, attribuzione, eventuale Content ID e hash del file. Verificare duplicati, stato live GitHub Actions e lock prima di dispatch.
3. Solo con gate PASS render privato, decode integrale H264/AAC, QA artistica distinta, titoli V356, cover, social, ZIP CRC, hash e link verificato. Nessuna pubblicazione, top-up o TTS alternativo.

**Contatori di questo ciclo:** 0 nuovi MP4, 0 nuove opere dichiarate complete, 0 spese, 0 pubblicazioni. Stato: `RESEARCH_CHECKPOINT_ONLY_SOURCE_AND_MUSIC_GATES_PENDING`. Le due pipeline produttive esistenti restano intatte.
