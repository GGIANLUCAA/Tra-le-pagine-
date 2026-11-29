# VisioneVideo V4 — fase 1, memoria contestuale (prototipo isolato)
Stato: proposta implementata in branch sperimentale; NON attiva in produzione. Nessuna modifica a main, master, cron, pubblicazione o budget. Il gate Facebook V3 e le direttive owner attive restano vincolanti; nessun nuovo invio autorizzato da questo documento.

## Riuso e confini
- docs/FACEBOOK_REELS_PUBLICATION_GATE_V3_20261129.md: gate di pubblicazione, non sostituire.
- docs/VISIONEVIDEO_FACEBOOK_QUALITY_FIRST_V2.md: selezione e QA, autorizzazioni, obiettivo 3/giorno.
- docs/ARTVISION_AUDIENCE_RESEARCH_V32.md: confronto candidati prima del render; usare storico Apify, non scraping per ogni video.
- src/creative_memory_v18.py: indice delle ricette e integrità; mantenere, non duplicare asset.
- src/quality_director_v17.py: controlli audiovisivi esistenti, da integrare senza trasformare anomalie artistiche in errori.
- docs/ARTVISION_EDITORIAL_POST_STANDARD_V28.md e docs/AUDIO_SOCIAL_QUALITY_RIGHTS_20261126.md: mantenere.
- Prima della produzione leggere docs/REGOLE_ATTIVE.md e config/editorial_rules.json. Non dichiarare integrazione dei renderer non verificati.

## Contratto della memoria
Ogni evento contiene ID univoco, testo originale/observazione, fonte, data, tipo, ambito, stato, formato, ID video, versione, prova oggettiva e riferimento approvazione ove pertinenti. Nessuna inferenza automatica delle intenzioni. Se una critica è ambigua, proporla come locale/pending, non globale. Formati iniziali: quattro varianti ArtVision; La Storia Rivive e altri progetti esclusi dal prototipo.
Tipi: technical_defect, local_correction, artistic_preference, success, benchmark_hypothesis, owner_directive.
Ambito video = ID+formato+versione esatti; format = una sola variante; project = quattro varianti ArtVision, non tutte le serie del repository.
Stati: pending, accepted, superseded, rejected. I pending non vincolano, i superati/rejected non sono applicati. La correzione locale non può avere ambito ampio. Un record accettato ampio richiede dichiarazione esplicita di ambito e riferimento di approvazione; il codice controlla la presenza, non autentica l'approvazione. Un difetto tecnico richiede ID del controllo oggettivo in allowlist e prova. Le preferenze, i successi e le correlazioni Apify sono consigli, mai gate automatici. L'output restituisce riferimenti, non cambia regole e non esegue QA.
Una regola generale nuova richiede confronto con regole attive, verifica fonte/approvazione, prova regressione, revisione e promozione esplicita. Per estendere una correzione a un'altra versione creare un record distinto con nuova motivazione. Conservare storico immutabile e revisione separata; persistenza, autenticazione, audit delle revisioni e applicazione automatica NON implementati qui.

## Cicli proposti (non attivati)
- Per nuovo video: selezione V32 con evidenze archiviate, brief regia, controllo contestuale, QA e diritti.
- Per pubblicazione autorizzata: V3 completo, readback, file servito, review post-pubblicazione.
- A evento: errore, blocco, claim; riusare i controlli esistenti e non riprovare alla cieca.
- Giornaliero: metriche proprie quando accessibili, finestre 24h/72h/7g/28g; dati assenti espliciti.
- Settimanale: aggiornamento incrementale Apify, solo con risorse autorizzate e domanda concreta; archivio consultabile senza chiamate.
- Mensile: revisione regole, conflitti, duplicati e rollback; nessuna promozione automatica.

## Test e passi successivi
python -m unittest discover -s tests -p 'test_contextual_feedback_v1.py' -v
1. Verificare test, schema record, sorgenti delle approvazioni e risoluzione ID/versioni canonici.
2. Inventario degli entrypoint reali e audit della copertura dei gate V3/V32/V17/V28.
3. Importare storico Apify con fonti, date e limiti; misure cumulative non uguali a risultati iniziali.
4. Integrare in modalità shadow (nessun effetto su produzione), confrontando decisioni con video approvati e casi negativi.
5. Solo dopo test e approvazione, collegare selettore e QA esistenti, con rollback. Non aggiungere cron né pubblicazione autonoma.
