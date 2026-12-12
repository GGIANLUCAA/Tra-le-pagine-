# Studio Android: attivazione e prima consegna reale — 30 novembre 2026

Lo studio è online: **https://artvision-control-preview.600led.workers.dev/studio**.
Il centro V14 preesistente resta all'indirizzo principale; il suo collegamento
«Crea video» apre lo studio. Non è stato sostituito con il vecchio pannello V9.

## Cosa è realmente verificato

La [run 46522867760](https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/46522867760)
ha completato un montaggio sul runner standard GitHub, con i veri originali
dal bucket R2 privato, identità OIDC firmata e restituzione dei sei file.
Commit eseguito: `dcc31ac0a76eb63a983daa9e6c7dd62a7ef027e7`, sul ramo
`feature/artvision-curated-agent-skills-20261112`.

Il collaudo «Studio Connection Check» usa due opere di Monet già disponibili
con riferimenti Cleveland Museum of Art CC0 e musica preesistente. Dura
**8,6 secondi**, 720×1280, 30 fps, H.264/AAC: verifica il collegamento e la
consegna, **non è una proposta artistica completa da 60–90 secondi**.

| File privato | Byte | Verifica aggiuntiva in questa sessione |
| --- | ---: | --- |
| MP4 | 639.726 | Download integrale, SHA256, decodifica integrale FFmpeg |
| Kit ZIP | 1.002.746 | Download integrale, SHA256, CRC; MP4 interno identico |
| Copertina JPG | 191.408 | Presenza, dimensione e hash verificati dal protocollo di consegna |
| Poster JPG | 230.311 | Presenza, dimensione e hash verificati dal protocollo di consegna |
| Progetto ZIP con originali | 12.839.775 | CRC sul runner; presenza, dimensione e hash sul deposito; non riscaricato integralmente in questa sessione |
| Verifiche JSON | 238 | Presenza e hash; attestazioni tecniche conservate nel registro |

SHA256 MP4: `59a4740591f179cbe8f066a39d9fa59389b0034c00d02b994c976c1e2754aa98`.
SHA256 kit: `1eef4f840a7f17926fd1e8dafb28a60463a08f0a5b8740bc048a07f0772e9a41`.
Il controllo esistente `ai_director_visual_qa_v1.py` sul vero MP4 non rileva
indizi tecnici problematici: **zero rilievi, nessuna approvazione artistica**.

Le prove riproducibili sono in `reports/studio-production-20261130/`:
metadati ffprobe, controllo download/ZIP, QA tecnico e registro di deployment.
Gli MP4 e gli originali non vengono committati nel repository pubblico.

## Accesso e uso da Android

1. Aprire lo studio in Chrome Android e scegliere l'accesso riservato.
2. Solo al primo accesso/configurazione, usare il collegamento per creare
   una chiave personale GitHub del proprietario `GGIANLUCAA`, limitata al
   repository `Tra-le-pagine-`: **Actions lettura/scrittura**, **Contents
   lettura**, Metadata lettura. Non usare la password GitHub e non inviare
   mai la chiave nella chat. Inserirla soltanto nel campo HTTPS dello studio.
3. La sessione cifrata dura otto ore. Selezionare **Crea**, scegliere Monet,
   Redon o Morisot, oppure caricare le immagini di un altro artista con
   fonte/licenza; controllare ordine, titolo e tempi nello storyboard.
4. Scegliere **Crea il video**. Il montaggio continua su GitHub anche
   chiudendo il browser. **Produzioni** mostra passaggi e inquadrature reali.
5. In **Video** aprire il player e scaricare il kit; il progetto completo
   permette di conservare ricetta e originali. I materiali restano privati.

**Limite di verifica:** in questa sessione il dispatch è stato effettuato
con l'accesso GitHub già disponibile nell'ambiente, dopo avere preparato il
solo progetto di collaudo con l'API amministrativa autorizzata. Il normale
accesso web e il pulsante di avvio con una chiave personale del proprietario
non sono ancora stati provati sul telefono. La credenziale del workspace
funziona dall'ambiente ma viene rifiutata dal login del Worker: non è stata
trasformata in una chiave web, né è stata indebolita l'autenticazione.
La precedente prova browser a 390×844 resta documentata nel rapporto del 23
novembre; non è una prova su un dispositivo Android fisico.

## Guasti risolti e test nuovi

- Il Worker non supportava `redirect: 'error'`: sostituito con `manual` e
  controllo esplicito degli esiti. La correzione era già consegnata; non
  ripetuto il suo test offline invariato.
- Run `46520876503`: collegamento iniziale fallito, messaggio generico;
  nessun render e nessuna consegna. Aggiunta diagnosi con metadati OIDC
  pubblici selezionati e redazione delle credenziali.
- Run `46521997301`: HTTP 403 prima della presa in carico. Riproduzione
  mirata: il client Python predefinito riceve da Cloudflare `error code:
  1010`; un identificativo esplicito raggiunge l'applicazione, che rifiuta
  correttamente una richiesta senza identità. Il runner ora usa
  `ArtVision-Studio-Runner/1.0`, mantenendo firma OIDC e controlli invariati.
- `python -m unittest discover -s tests -p test_studio_actions_diagnostics.py -v`:
  **3 PASS**, inclusi identificativo client, divieto redirect e redazione.
- Una sola nuova esecuzione dopo la correzione, run `46522867760`: **SUCCESS**.
  I due tentativi falliti restano nella cronologia; nessun retry cieco.
- Sul nuovo artefatto: `ffprobe`, decodifica completa `ffmpeg -v error
  -xerror ... -f null -`, SHA256, ZIP CRC e script QA già presente: **PASS**.
- `/studio`, CSS, JavaScript e ritorno `/control-center`: HTTP 200;
  download video anonimo: **401**. Bucket `artvision-studio-private` con
  r2.dev disabilitato e nessun dominio pubblico associato.

Le tre skill del progetto sono presenti con frontmatter `name`/`description`:
`artvision-regia-umana`, `artvision-video-evidence`, `artvision-ci-triage`.
Applicate le ultime due per diagnosi e consegna. La skill di regia resta
applicabile alla preparazione/revisione dei futuri video, senza attribuire
un'approvazione umana a questo collaudo. Non serve installare copie esterne.

## Ambito e prossimi passi

La produzione diretta oggi riguarda **ritratti musicali d'artista**. Il
centro mantiene i percorsi Monet, Redon e Morisot e l'upload di nuove opere;
non si dichiarano già collegati ArtVision 4×1/Museum, Narrazione Libri,
La Storia Rivive, Giuliano, WOW LAB o tutti i moduli V3–V7.

Il prossimo controllo utile è il primo accesso del proprietario dal telefono
con una normale chiave personale, senza rifare il render di collaudo.
Poi conviene collegare un altro motore esistente alla volta, con i suoi
controlli di fonti, audio, regia e consegna. La valutazione della qualità
emotiva richiede la visione/ascolto dei film interi e un confronto umano.

Nessuna modifica o merge su main, nessun social/Release pubblico, nessuna
generazione Vidu/Gemini/OpenRouter, acquisto o nuovo cron. Il limite di
cinque avvii/giorno è conservato: il 30 novembre sono stati riservati tre
avvii, due falliti prima del render e uno completato. Lo spazio privato R2
e il Worker usano le quote dell'account già autorizzate; non si promette
hosting illimitato gratuito.
