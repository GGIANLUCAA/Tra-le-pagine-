# Universal API Engine — collaudo progressivo e catalogazione (04/12/2026)

## Obiettivo owner
Collaudare progressivamente tutte le funzionalità scoperte, senza scartare prematuramente servizi deboli o apparentemente guasti. Mantenere separati cataloghi, provider, operazioni, test e prove reali. Nessun nuovo account, chiave a pagamento, pubblicazione, cron o deployment. Non modificare altri motori del progetto.

## Pipeline operativa
1. Deduplicare i riferimenti di documentazione e mantenere tutte le fonti originali. Una scheda di directory non prova accesso anonimo.
2. Leggere documentazione ufficiale, OpenAPI ed esempi. Selezionare richieste pubbliche in sola lettura, con input di controllo non personali e criteri semantici attesi. Nessun fetch automatico di URL arbitrari importati.
3. Aggiungere casi approvati a `reviewed_get_cases_v1.json` (GET JSON) oppure adattatori parametrizzati in `keyless_operations.py` con casi espliciti in `catalog_manager_v1.py`. La coda generale ora supporta JSON, XML/SVG, CSV, testo e PNG con validazione specifica, limite di risposta e SHA-256 ove disponibile. Le dichiarazioni DTD esterne vengono rimosse senza risolverle, le entità e i sottoinsiemi interni restano vietati. Identificazione OAI, catalogo di tabelle e recupero dei record sono capacità distinte.
4. Eseguire batch limitati; default 4 worker indipendenti, una sequenza per host, 2 secondi di intervallo tra richieste sul medesimo host. Applicare limiti più restrittivi pubblicati dal provider. Nessun retry cieco: 401/403/429 fermano il gruppo; rispettare le quote e Retry-After. Gli endpoint che richiedono test POST o altri metodi necessitano di revisione specifica, nessuna scrittura remota.
5. Validare contenuto, non soltanto HTTP 200: schema, valore atteso, identità, significato. Un risultato vuoto o sbagliato non passa.
6. Registrare case_id/revisione, tempo, esito, URL pubblico, validazione, prove e azione successiva. Dopo ogni run conservare `case-results.json` in `evidence/registry-case-results-v1.json` tramite commit e aggiornare `registry-summary-v1.json`. Il resume evita di rieseguire la stessa revisione anche se fallita; un nuovo tentativo è autorizzato solo per una modifica tecnica motivata e con una nuova revisione. Conservare storia, non sovrascrivere evidenze storiche.
7. Classificare SAMPLE_OK (campione positivo), PARAMETERIZED_OK (adattatore parametrizzato collaudato), METADATA_ONLY, PENDING, ACCESS_HOLD, QUOTA_HOLD, AUTH_REVIEW, ENDPOINT_REVIEW, CONNECTIVITY_REVIEW, RESPONSE_REVIEW, SUSPENDED_REMOTE. Una risposta positiva non equivale a uptime, accesso illimitato o approvazione produzione/diritti.
8. Confrontare servizi equivalenti con stessi input e criterio atteso, copertura, correttezza, limiti gratuiti, latenza e dipendenze condivise. Etichette PRINCIPALE, RISERVA, COMPLEMENTARE, RECUPERABILE, ARCHIVIATA richiedono valutazione esplicita con evidenze. Un solo campione positivo non basta a classificare il vincitore; non eliminare le alternative con funzionalità esclusive. La classificazione automatica attuale assegna UNRANKED, non inventa un vincitore.
9. Diagnosi: correggere endpoint o parametri secondo documentazione, controllare DNS/TLS/HTTP, verificare status ufficiale, issue e forum. Massimo 2–3 strategie differenti motivate; nessun aggiramento di restrizioni. Sospensione remota e software locale sono stati separati (es. Octocrawl).
10. Estendere per famiglie di protocolli e per utilità; mantenere le liste di Tokyo, Dateno e gli indici dataset come inventari separati, non sommarli ai test live. Non fare milioni di chiamate indiscriminate.

## Esecuzione
```bash
python tools/free_api_engine/catalog_manager_v1.py --self-test
python tools/free_api_engine/catalog_manager_v1.py --resume tools/free_api_engine/evidence/registry-case-results-v1.json --live --workers 4 --limit 25 --out api-registry
```
Senza --live produce un report offline. Il parametro limit non può superare 100 e workers non può superare 8; vengono eseguiti soltanto casi approvati ancora non presenti nel resume. Prima di ampliare il batch verificare rate limit/termini per provider. Il workflow `.github/workflows/free-api-registry-v1.yml` resta limitato al ramo di sviluppo e a esecuzioni esplicite; non è uno scheduler permanente. Il dispatch potrebbe richiedere che il workflow sia anche nel ramo predefinito.

Output: registry.json (tutti i record e puntatori), ready.csv (solo adattatori parametrizzati positivi), samples.csv (campioni positivi da integrare), diagnostics.csv (problemi e pendenti), case-results.json (resume). Artifact 30 giorni; prove compatte persistenti in Git. Nessun dato di telaio o altro dato privato nel repository.

## Primo ciclo verificato
Run 47351602993; 5/5 casi reali con controllo del valore atteso, 5/5 unit test. 119 record (10 parametrizzati positivi, 84 campioni positivi, 25 altre condizioni), 1637 puntatori (54 con corrispondenza documentale a record). Non sono provider unici. Versione 2 della coda aggiunge 13 casi GET e due verifiche colore con uguale input; attendere i log effettivi prima di dichiarare i risultati. Il registro non è ancora una API gateway operativa né un tester automatico di qualsiasi specifica.

## Aggiornamento collaudo progressivo
Il lotto 5 (run 47364111043) ha completato 97 nuove revisioni di caso, 82 positive. Include nuove operazioni, test semantici di funzionalità già note e recuperi mirati: non equivale a 82 nuovi provider. La coda conserva gli esiti e non ripete gli stessi case_id. La versione successiva del registro distingue anche URL di richiesta e hostname distinti tra i casi positivi, senza equipararli a provider indipendenti. Il file comparisons.json conserva confronti su input uguali; nessuna eliminazione automatica delle alternative. I nuovi lotti restano esecuzioni esplicite nel ramo di sviluppo, con 4 worker e limite massimo di 100 casi revisionati per ciclo.

## Stato al termine del lotto 10
405 revisioni eseguite, 317 positive su 242 hostname distinti; 493 record nel registro integrato, di cui 397 positivi. Lotto 11: 39 richieste curate per nuovi portali pubblici, dati statistici, patrimonio culturale, meteo e trasporti asiatici. Non contare gli esiti prima della verifica del run. I 1.637 puntatori di documentazione restano un inventario distinto dai collaudi. Nessun nuovo cron o merge.


## Aggiornamento formato e recupero (lotti 8–13)
Il registro supporta direttamente JSON, XML/SVG, CSV, testo e PNG. Le verifiche OAI Identify, ListMetadataFormats e i feed RSS sono capacità limitate distinte dalla ricerca e dal recupero di documenti. Le risposte XML sono analizzate senza dereferenziare DTD esterni; entità e subset interni sono rifiutati. Le codifiche legacy ammesse sono esplicite. Il lotto 12 (run 47431472905) ha eseguito 76 revisioni nuove, 54 positive: 520 casi persistiti, 405 URL di test positivi, 300 hostname distinti positivi, 606 record di registro di cui 484 positivi. Non sono 484 provider unici.
Il lotto 13 introduce negoziazione esplicita di formato JSON:API e decompressione gzip limitata sia in ingresso sia in uscita, senza disattivare TLS o seguire redirect. La documentazione Digitraffic (https://www.digitraffic.fi/en/support/instructions/) spiega HTTP 406 quando non viene richiesta compressione gzip. I casi precedenti restano immutati; nuove revisioni documentano la correzione. deps.dev: https://docs.deps.dev/api/v3/. Non rieseguire ciecamente i casi sospesi o bloccati per quote.
