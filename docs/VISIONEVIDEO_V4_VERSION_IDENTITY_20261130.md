# VisioneVideo V4 — fase 6, identità delle versioni
Modalità shadow, nessuna modifica a main, master, catalogo, automazioni o pubblicazioni.
## Riuso
- data/archivio-generale/opere.json, schema artvision-master-registry-v1, blob b6df0bef880e9414080018065949ef4d76fa90f8, snapshot 2026-11-29T20:17:14+00:00.
- scripts/artvision_master_registry_v1.py e scripts/artvision_preflight_duplicate_v1.py rimangono i componenti esistenti di inventario e controllo duplicati. src/studio_integrity_v9.py rimane il componente di verifica byte. Non duplicare catalogo o master.
- tools/meta_reels_worker_v3.py su main contiene ledger e binding di identità per pubblicazione; non sostituirlo con la memoria editoriale.
## Nuovo componente
src/version_identity.py (blob 4c3948c6e7a43a3b9a7aa336c290030122215dfd) legge il registro esistente per ID esatto e variante, restituisce candidati documentati e ambiguità senza promuovere alcun master. Non autentica approvazioni, non verifica byte, non risolve alias. Le varianti Impact/Cromatica non vengono assimilate implicitamente a Standard.
tests/test_version_identity.py (blob d93e35df6cb02847c3901ec27755cc1a93071e9b): 10/10 test realmente eseguiti in Python su copie locali identiche ai blob GitHub. Comando PYTHONPATH=src python -m unittest discover -s tests -p test_version_identity.py -v. Non CI e non intera suite V4.
## Audit effettivo del registro
Analisi JavaScript in sola lettura del JSON completo, stessa classificazione hash del nuovo modulo, non esecuzione del modulo Python sul registro completo. 118 opere, 1 esclusa o non confermata come non esclusa; 468 slot delle 117 rimanenti: 136 con un hash documentato distinto, 2 con hash distinti concorrenti, 330 senza hash classificato render_documentato. Di questi ultimi 15 hanno state=render_documentato. I contatori generali del registro riportano 153 render documentati, 568 elementi sito, 213 fascicoli di produzione. Non sono conteggi di master approvati o file verificati oggi.
Ambiguità: pieter-bruegel-the-elder-the-fall-of-the-rebel-angels-1562, critico_standard (2 hash), cinema_standard (3 hash). Non scegliere per data, numero versione, nome del file o risoluzione. Recuperare dossier e riferimenti approvazione, SHA esatto e verifica dei byte prima di proporre il master.
## Prossimi passi
1. Risolvere le due ambiguità da fonti originali e verificare i 15 slot documentati senza hash, senza alterare dati storici.
2. Collegare identità canonica, approvazione, stato editoriale e SHA verificato al journal; distinguere correzioni artistiche, difetti oggettivi, quarantena social e revisioni. Verificare anche collisioni cross-variant, evidenze conflittuali e mapping degli alias. Il bridge attuale non certifica un master.
3. Collegare selettore e supervisore in modalità shadow, aggiornare indice rispetto a main, rieseguire tutta la suite V4 e testare MP4 fisici.
Nessun nuovo credito API utilizzato; nessun cron, pubblicazione o intervento sui master.
