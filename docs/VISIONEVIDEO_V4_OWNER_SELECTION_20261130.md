# VisioneVideo V4 — fase 11: compatibilità selezione esplicita, 30/11/2026
Modalità sperimentale, nessuna modifica a main o ai master, nessun invio.
## Divergenza
All'inizio il ramo di integrazione era +22/-9 rispetto a main fca0517c527719a515ab8a9af5e753709123a63d. I nove commit hanno modificato AGENTS, START_HERE, report learning, labels, gate/run/live quality Meta e test del gate. Non è stato fatto merge o porting cieco; l'indice resta riferito alla base pin 6f4119dde16e0fb47d9878a617581510fb7a120f con due modifiche sperimentali intenzionali. Prima dell'integrazione reale riesaminare nuove fonti e regressioni.
## Conflitto e soluzione parziale
V32 consente un solo candidato con selection_mode=user_specified e istruzione esplicita; il gate social V3 richiedeva sempre almeno un'alternativa. Non inventare alternative o cambiare il soggetto imposto.
- tools/meta_reels_editorial_v3.py blob b00ecbb442a0fa1d2d3ae10798ea673b32579965: eccezione soltanto stage plan, manifest assente, alternatives esattamente [], progetto ArtVision con work_id/topic/formato/digest corrispondenti, V32 user_specified, istruzione non vuota, candidato artista/opera e selected_work corrispondente al piano. Warning OWNER_SELECTED_PRE_RENDER_ONLY. Tutti gli altri controlli invariati; non autenticata l'origine dell'istruzione. Il CLI senza progetto non concede eccezione.
- src/artvision_social_preflight_v3.py blob 0cf788799f25e7fd5037e3627ec009db95070ae3: passa il progetto già legato al digest al checker.
- P12 resta review_required: il gate release non concede questa eccezione, manca binding verificabile del dossier finale all'istruzione originaria. Non fingere una soluzione end-to-end.
- Indice aggiornato soltanto per questi due blob, 5eb6b2b76e3fd8a7e9719d706ae10d3e396848f1.
## Collaudo eseguito
Nella sandbox locale: modulo checker ricostruito byte-identico al blob GitHub b00ecbb442a0fa1d2d3ae10798ea673b32579965, test precedente byte-identico a04f7a60ee23d48cd493c0884ffc76c6c50fb85e, nuovo test byte-identico 9af9fd7af776a5e01c83bf081109e89b477f294c. Eseguito PYTHONPATH=. python -m unittest discover -s tests -v nella cartella isolata con soli due file di test. Risultato 21/21 PASS: 11 nuovi, 10 precedenti. Dipendenze isolate: funzione canonical/digest riprodotta dal worker; stub summarize intenzionalmente non invocato. Non è test del worker, preflight V16 completo, CI, release reale o intera suite V4. Nuovo test salvato commit fa11d73dc695fab3269de6c08fa90235161052bf, hash riletto uguale.
## Prossimo gate
1. Verificare su dossier reale selezione libera V32 e owner-specified, binding al master/dossier release; non indebolire diritti/QA/autorizzazioni.
2. Allineare cambiamenti main successivi, eseguire suite completa V4 e Meta/V16, non unire automaticamente branch divergenti.
3. Collegare supervisore a un singolo percorso in shadow, con MP4 e QA effettivi. P09 nomi/hashtag ancora aperto. Nessuna nuova spesa Apify/TTS o automazione avviata manualmente; non verificati trigger CI automatici.
