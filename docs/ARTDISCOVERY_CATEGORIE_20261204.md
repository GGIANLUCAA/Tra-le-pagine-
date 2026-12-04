# ArtDiscovery — categorie pittoriche tematiche e acquisizione

**Versione:** 04 dicembre 2026  
**Ambito:** ArtDiscovery Engine, ramo `artdiscovery/v2-archive-20261203`.  
**Configurazione collegata:** `tools/artdiscovery/collections/thematic-categories.json`; i termini di ricerca operativi sono esposti anche da `tools/artdiscovery/pilot.py`.

## Obiettivo

Costruire una biblioteca ampia di riproduzioni di opere pittoriche autentiche, selezionate per bellezza artistica, originalità, emozione, impatto visivo e potenziale interesse social. Il primo obiettivo è 100–300 immagini di qualità per categoria (2.500–7.500 in totale). È un obiettivo di crescita, non un tetto; la qualità prevale sul conteggio e le categorie possono restare sotto quota mentre la ricerca continua.

## Categorie ufficiali

| ID | Categoria | Macroarea |
| --- | --- | --- |
| bambini_infanzia | Bambini e infanzia | Persone |
| fanciulli_ragazzi | Fanciulli e giovani ragazzi | Persone |
| donne_anziane | Donne anziane | Persone |
| uomini_anziani | Uomini anziani | Persone |
| giovani_donne_fanciulle | Giovani donne e fanciulle | Persone |
| donne_piedi_scalzi | Donne a piedi scalzi | Persone |
| baci_amori_abbracci | Baci, amori e abbracci | Persone |
| madri_figli | Madri e figli | Persone |
| animali | Animali | Natura |
| gatti_animali_misteriosi | Gatti e animali misteriosi | Natura |
| figure_mitologiche | Figure mitologiche | Mitologia |
| demoni_inferi | Demoni e presenze infernali | Mitologia |
| angeli_celesti | Angeli e creature celesti | Mitologia |
| morte_aldila_trapasso | Morte, aldilà e trapasso | Vita e aldilà |
| paura_terrore_inquietudine | Paura, terrore e inquietudine | Vita e aldilà |
| inquietanti_enigmatici | Quadri inquietanti ed enigmatici | Vita e aldilà |
| assurdi_strani_bizzarri | Quadri assurdi, strani e bizzarri | Surreale |
| mostri_creature_fantastiche | Mostri e creature fantastiche | Mitologia |
| alchimia_magia_esoterismo | Alchimia, magia ed esoterismo | Esoterismo |
| streghe_donne_misteriose | Streghe e donne misteriose | Esoterismo |
| pachamama_madre_terra | Pachamama e Madre Terra | Natura |
| terra_natura_aldila | Connessione tra terra, natura e aldilà | Natura |
| foreste_incantate_natura_spirituale | Foreste incantate e natura spirituale | Natura |
| solitudine_malinconia_visioni | Solitudine, malinconia e visioni interiori | Vita interiore |
| surrealismo_sogni_incubi | Surrealismo, sogni e incubi | Surreale |

La configurazione macchina mantiene parole chiave in più lingue e può essere ampliata con sottocategorie e varianti ortografiche. Una corrispondenza testuale è soltanto un candidato: non prova che l'oggetto sia un dipinto o che i suoi diritti siano verificati.

## Selezione visiva e classificazione

Esaminare l'immagine reale, non basarsi sul solo titolo o sulla descrizione. Verificare che sia una pittura autentica: escludere fotografia, scultura, illustrazione moderna o altra tipologia quando il record o l'ispezione lo dimostrano. Se la tipologia è incerta, registrare il dubbio e non conteggiarla come pittura verificata.

Assegnare una classe editoriale:

- **TOP eccezionale**
- **Molto bella**
- **Buona**
- **Mediocre**
- **Scartata**

Valutare separatamente bellezza, originalità, intensità emotiva, impatto immediato, leggibilità su smartphone, potenziale copertina, potenziale per animazione cinematografica, interesse social stimato e qualità tecnica della riproduzione. I punteggi prodotti dall'AI sono stime, non prestazioni social. Chiamare “misurati” reach, retention, condivisioni o altri risultati solo quando esistono dati osservati e attribuibili.

Sono ammessi dipinto intero e crop fedeli di volti, sguardi, mani, gesti, animali, simboli, dettagli e composizioni verticali. Non ritoccare, ricostruire o alterare artificialmente l'opera. Ogni crop deve mantenere il collegamento al dipinto, all'esemplare, alla fonte e alla regione ritagliata. Per una stessa opera conservare il quadro intero e dettagli solo quando aggiungono valore visivo distinto; scene indipendenti in opere complesse possono richiedere più dettagli.

## Deduplicazione

Usare insieme SHA-256 per identità binaria, hash percettivo per immagini simili, riconoscimento dell'opera/esemplare e confronto semantico o visivo. Tra riproduzioni della stessa immagine conservare la migliore in base a risoluzione, nitidezza, fedeltà cromatica, compressione, completezza e autenticità. Non archiviare copie per ogni categoria: un asset può appartenere a più categorie tramite relazioni di catalogo. Mantenere riferimenti alternativi alla fonte senza duplicare i byte selezionati. Un crop significativo è un asset derivato collegato al sorgente, non una seconda copia indistinguibile.

## Fonti, accesso e diritti

Ampliare continuamente la ricerca internazionale presso musei, archivi, biblioteche, collezioni universitarie, Wikimedia Commons, WikiArt e altri cataloghi pertinenti. Cercare raccolte tematiche complete oltre ai singoli oggetti. Rispettare API, termini, autenticazione, rate limit e access controls; isolare gli errori individuali e proseguire con fonti sane. Non aggirare HTTP 403, 429 o altre restrizioni.

Registrare separatamente provenienza, accesso/copia consentiti, tipo dell'asset, licenza e riutilizzo commerciale/social. Diritti non noti possono consentire scoperta e revisione privata solo quando la fonte permette quel recupero; lo stato resta `UNKNOWN` e blocca uso produttivo, pubblicazione e download autorizzato fino alla verifica. Accessibilità pubblica non equivale a licenza. Non dichiarare una miniatura come originale.

### Prima raccolta prioritaria

Acquisire e verificare la categoria diretta Wikimedia Commons [Portrait paintings of old women](https://commons.wikimedia.org/wiki/Category:Portrait_paintings_of_old_women) tramite API categorymembers con continuazione. Contare solo i membri diretti, senza sottocategorie, aggiornando il totale live. Per ogni file risolvere immagine, diritti e accesso attraverso i gate esistenti; mantenere titolo originale, fonte, artista se noto, dimensioni, SHA-256, classe pittorica, esito visivo e ricevuta. Distinguere enumerati, tentati, byte verificati, duplicati, non pitture, esclusi e pendenti. Il conteggio storico “circa 249” è un riferimento iniziale, non il totale attuale né prova di acquisizione.

## Deduplicazione e galleria

Integrare soltanto asset realmente acquisiti e verificati nella sezione ArtDiscovery del Video Library Studio. Separare le opere trovate online, le foto estratte dai video, ArtMotion e ArtVision. Organizzare la navigazione per macroarea, categoria, qualità, artista e tipologia (intero/dettaglio). La galleria deve consentire vista completa e schermo intero, miniature ridimensionabili, filtro TOP, fonte, opera originale con dettagli collegati, assegnazione ai progetti, selezione per animazione e download dei soli asset autorizzati. Link, record, anteprime, build locale e pubblicazione sul sito sono stati diversi: dichiarare visibilità pubblica solo dopo verifica reale del sito e dei permessi.

## Archiviazione e vincoli economici

Riutilizzare gli archivi Cloudflare e Hugging Face già previsti. Evitare copie tra provider e conservare hash, byte, origine, tipo, licenza/access basis e ricevuta. Applicare i gate vigenti di quota complessiva, privacy, scrittura limitata, costo zero e verifica byte-per-byte prima di ogni trasferimento. Non cancellare materiale esistente, non cambiare routing di produzione, non distribuire pubblicamente e non attivare servizi o spese aggiuntive senza autorizzazione.

## Resoconto obbligatorio per ciclo

Riportare conteggi distinti e dimostrabili per candidati individuati, immagini scaricate e byte verificati, analisi visive reali, TOP, duplicati esclusi, archiviate per destinazione, realmente visibili sulla galleria, stato per ciascuna categoria, spazio usato e blocchi. Separare candidati, anteprime autorizzate, download temporanei, asset persistenti, upload remoti e visibilità sito. I risultati di test sintetici non contano come immagini reali o valutazioni artistiche.

## Stato iniziale della categoria anziane

Il run Actions [47302370592](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/47302370592) è stato avviato per registrare la raccolta completa nell'integrazione galleria. Al momento del handoff, il job archive aveva superato unit tests ed era in raccolta/analisi; verifica anteprime, dry-run archivio privato e build galleria erano ancora pending. Non dichiarare completato finché le prove aggiornate del run non mostrano gli esiti e non sono verificati i byte/accessi corrispondenti.
