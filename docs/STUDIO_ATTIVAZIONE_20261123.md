# Attivazione autorizzata del centro — 23/11/2026

L'utente ha autorizzato deploy e archiviazione R2 dopo la stima del costo.
Main, pubblicazione video e generazioni API restano esclusi.

Il pannello online risultava **V14**, più recente del sorgente iniziale del
ramo. Prima del deploy ne sono stati salvati codice e impostazioni e si è
composto lo studio nel Worker effettivo, preservando le funzioni V14 e il
binding `VIDEO_LIBRARY`. Il nuovo script `scripts/compose-studio-live.py`
rende riproducibile questa composizione senza effettuare chiamate o deploy.

Bucket dedicato `artvision-studio-private`: r2.dev disabilitato, nessun dominio
pubblico. Trasferiti 92 oggetti per 317.853.748 byte, con checksum R2 e HEAD
autenticati verificati. Comprendono 91 oggetti dello studio e il sorgente di
deployment. L'importatore temporaneo era protetto, limitato a manifest con
hash e scadenza; è stato eliminato al termine del trasferimento.

Il browser sul vero URL `/studio`, con viewport Android 390×844, ha verificato
tre percorsi/film, creazione del progetto Monet con 18 opere e durata prevista
89,7 s, storyboard, player del master reale 720×1280 e ZIP scaricato integralmente.
CRC e SHA256 dello ZIP corrispondono all'originale. Nessun errore JavaScript o
overflow orizzontale. Il collegamento `/control-center` riporta alla V14.

Il primo accesso reale ha rilevato una differenza dal runtime Node:
Cloudflare Workers **non implementa `redirect: "error"`** e genera TypeError
prima di inviare la richiesta. Corrette le tre richieste del gateway a
`manual`, con controllo dello stato HTTP. I reindirizzamenti non vengono
seguiti e le credenziali non vengono inoltrate ad altri host. Aggiunto il
test del rifiuto di un redirect GitHub; **14 test cloud PASS**. Riferimento:
https://developers.cloudflare.com/workers/runtime-apis/request/ .

L'accesso GitHub già configurato nel workspace identifica il proprietario ed
è disponibile per il collaudo tramite CLI. Il collegamento personale dal
telefono resta separato: nessuna chiave va incollata nella chat. I token non
compaiono in codice, report o log. Il collaudo del nuovo job Actions reale
deve essere documentato con run e byte restituiti; il successo dei controlli
PR precedenti non viene usato come sua prova.

Le evidenze del rollout vengono conservate in
`reports/studio-production-20261123/deployment/` senza credenziali.
