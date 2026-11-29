# VisioneVideo V4 — registro persistente delle proposte, fase 5
Stato: ramo sperimentale, nessuna integrazione in produzione. Riuso di contextual_feedback_v1 (blob 9e535e116856018f6ebe63c097517d3a36467f85). Il registro non è un nuovo regolamento.
## File e collaudo
- src/context_journal_v1.py, blob d259bc31d40127cef26f82d814edae5c4fd24944
- tests/test_context_journal_v1.py, blob c3dfd771304991cf667bc8a8d4a9f6de6d8846a5
- data/visionevideo/context_journal_v1.json, blob 58ca96e0eeaf0435bf914a1b878fb0572fa1e313
- Test effettivi Python locali: 13/13 PASS; hash git blob di modulo dipendente, modulo nuovo e test identici a GitHub. Non CI e non suite completa precedente.
- Registro inizializzato con una proposta V4-SCOPE-001 basata su direttiva owner già esistente 22/11 e osservazione contestuale del 29/11; parafrasi esplicita, stato pending, nessuna approvazione inventata. Head iniziale c4cf420856237da0bdd3f249345323a15c62bca22161a861aab528c46d3e5c06, calcolato con codice Python testato e contenuto GitHub riletto identico.
## Procedura
Il modulo replay verifica sequenza, hash SHA256, schema, identificativi e transizioni. append è puro: produce un nuovo oggetto senza cambiare il precedente. Eventi ammessi: propose (solo pending, nessun approval_ref), retire (rejected/superseded con motivazione e fonte); nessuna promozione/approvazione implementata. Una critica locale necessita di ID opera/video, formato e versione. I successi non sono difetti.
Per un aggiornamento GitHub: leggere il blob corrente e la head precedentemente ancorata; replay con expected_head; costruire append; aggiornare esclusivamente il file journal sul branch dedicato usando SHA blob corrente (compare-and-swap API); rileggere, verificare nuova head e conservare ricevuta commit. Se conflitto, rileggere e riconciliare, mai sovrascrivere. Questo percorso di scrittura concorrente è una procedura proposta, non un adapter GitHub collaudato. La catena hash rileva corruzione rispetto a una head fidata; non autentica l'owner e non impedisce riscrittura totale se manca un ancoraggio fidato. Non salvare segreti, token, dati personali o payload non necessari.
Comando:
PYTHONPATH=src python src/context_journal_v1.py data/visionevideo/context_journal_v1.json --expected-head c4cf420856237da0bdd3f249345323a15c62bca22161a861aab528c46d3e5c06
## Prossime priorità e criteri di completamento
1. Identità e versioni canoniche: riusare catalogo esistente, legare ogni record a SHA MP4, distinguere prova/revisione/master e approvazioni con evidenza. Cinema Impact/Cromatica non mappati a Standard automaticamente.
2. Approvazioni: procedura verificabile separata, non dedurre autorizzazione da stringhe, non cambiare direttive permanenti senza mandato. Solo dopo collegare journal al supervisore shadow.
3. Allineare main: ultimo confronto +18/-7 prima di questo lavoro; V3 aggiornato e nuovo gate Meta da riusare. Non sostituire main né aggiornare hash senza rileggere fonte.
4. Rieseguire suite completa V4 dopo fix success_refs e journal. Collaudo su MP4 fisici recuperati, con hash e ascolto/revisione reali; assenza file = non verificato.
5. Collegare un solo entrypoint esistente in shadow, confrontare con QA attuale, nessuna modifica dei master approvati. Solo dopo verifica e autorizzazione integrare gradualmente.
6. Meta Insights giornaliero e Apify incrementale settimanale come proposta; non attivare nuovi cron, spese o pubblicazioni.
