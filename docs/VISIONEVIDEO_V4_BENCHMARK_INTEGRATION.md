# VisioneVideo V4 — cache Apify e integrazione shadow, fase 2
Stato: cache storica compilata e lettore offline collaudato isolatamente. Nessuna integrazione in produzione, nessun cron, nessuna richiesta Apify e nessuna autorizzazione di pubblicazione.
## Utilizzo
python src/benchmark_context_v1.py research/visionevideo_benchmark_cache_v1.json --format critico_standard
Formati: cinema_standard, cinema_museum, critico_standard, critico_museum. Le osservazioni sono consultive. La cache riporta dati dal report storico 28/11; gli artifact raw dei run non sono stati riletti in questa fase. Nessuna stima di views, nessuna licenza derivata dai benchmark. Aggiornamento incrementale settimanale solo quando autorizzato; in caso di mancato aggiornamento dichiarare la data dello snapshot.
## Integrazione proposta, non attiva
1. Audience Research V32: leggere cache filtrata per formato e conservare ID evidenza, osservazione, ipotesi e limite nel brief. Non aggiungere punteggio se il dato non è disponibile. Mantenere ricerca museale e confronto candidati già richiesti.
2. Creative Memory V18: mantenere indice asset e ricette; contextual_feedback_v1 fornisce riferimenti locali, preferenze, successi e candidati a verifica. Nessuna promozione da stringa approval_ref non verificata.
3. Quality Director V17: mantenere misure esistenti e distinguere anomalie da difetti; non usare un benchmark per imporre un nuovo gate.
4. Editorial Post V28: usare fatti documentati e originalità; nessuna duplicazione di caption concorrenti.
5. Facebook V3: rimane l'unica procedura di pubblicazione obbligatoria insieme alle direttive attive; non sostituire i limiti audio, i diritti o autorizzazioni.
## Verifica riproducibile
PYTHONPATH=src python -m unittest discover -s tests -p 'test_benchmark_context_v1.py' -v
PYTHONPATH=src python -m unittest discover -s tests -p 'test_contextual_feedback_v1.py' -v
Eseguiti in sandbox Python su copie esatte (hash git blob confrontati con lettura GitHub): 6+15 test PASS. Non è CI del repository e non è test di pipeline o di un video reale.
Blob codice benchmark: 80664d956fed0284e7338d7139ada3076c640262; test: 2acd1f370d1fcc61f8022c434fc6a46ad9907e4e.
Blob codice memoria: 069195eee7a1edbfac5e8d8a5aa4aea0294be231; test: da9db4d8a9b6a8afe75dc1f44238846b16aeb08f.
Cache: 7 ID distinti, 6 osservazioni Cinema, 7 Critico, riferimenti e limiti presenti; validazione strutturale dopo readback, non collaudo con artifact raw.
## Prossimo gate
Inventario entrypoint reali, associazione ID canonici video e versioni, ledger persistente e autenticazione approvazioni, prova shadow su un master già approvato (nessuna modifica) e su un caso difettoso. Verificare assenza di regressioni prima di integrazione. Non attivare scritture, cron o pubblicazione senza mandato.
