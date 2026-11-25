# ArtVision Social Autopilot — preflight, non attivo
Stato 25/11/2026: accesso Facebook verificato in browser; dashboard Meta Developers non ancora accessibile. Nessun token acquisito, nessuna pubblicazione. Branch di preparazione separato da main.

## Configurazione proprietario
1. Accedere a https://developers.facebook.com/apps/ e completare registrazione/verifiche. Creare app per gestione della propria Pagina, evitando duplicati.
2. In https://developers.facebook.com/tools/explorer/ scegliere l'app e autorizzare solo le necessità effettive: pages_show_list, pages_manage_posts, pages_read_engagement e read_insights per analisi, secondo requisiti del caso d'uso. Verificare ruoli, eventuale revisione e scadenza token.
3. Identificare la Pagina corretta e ottenere un Page access token tramite il flusso ufficiale. Non condividere token in chat, commit, screenshot o output.
4. In GitHub Settings > Secrets and variables > Actions creare META_PAGE_ACCESS_TOKEN (secret), META_PAGE_ID e META_GRAPH_API_VERSION (variables). La versione deve essere supportata dall'app, non indovinata. Repo pubblico: niente credenziali nel codice.
5. Eseguire manualmente tools/meta_page_preflight.py in ambiente fidato con queste variabili. Il controllo GET /me?fields=id,name prova solo identità della Pagina; non prova permessi di scrittura, stato monetizzazione o validità futura.

## Fase successiva (non implementata e non attiva)
- Integrare i dossier editoriali esistenti e URL canonici MP4, non URL /watch/ come sorgenti video. Non accedere a master privati o file nascosti; richiedere QA, diritti commerciali di immagine e audio, autorizzazione social e verifica MP4 reale. Testo Facebook specifico e rivisto; niente placeholder.
- Definire coda persistente e privata, univoca per hash/opera/variante e Pagina, con lock e riconciliazione degli ID Meta. Evitare retry di POST incerti; arrestare su errori di sicurezza, rate limit, token e policy. Mai log di token.
- Usare endpoint ufficiale Page Video Reels, controllare specifiche e dichiarazione AI quando richiesta. Prima test di lettura, poi singolo test di pubblicazione con autorizzazione esplicita; verificare visibilità e riproduzione prima di qualsiasi attivazione.
- Obiettivo iniziale: massimo tre contenuti al giorno, fuso Europe/Rome, senza duplicati; nessun cron aggiunto in questo branch. Attivazione solo dopo approvazione esplicita e verifica quote/costi GitHub.
- Nessuna promessa di idoneità a monetizzazione o visibilità; monitorare stato pagina e metriche realmente disponibili.
- Non modificare i master o distribuire Worker da questa feature; rispettare la riconciliazione di sicurezza prevista dal progetto.

Riferimenti: https://developers.facebook.com/docs/graph-api/reference/page/video_reels/ ; https://developers.facebook.com/docs/graph-api/reference/page/ ; https://developers.facebook.com/docs/insights/get-started ; docs/VIDEO_LIBRARY_GPT_LINK_POSTER_20261123.md.
