# ArtVision — GraphPost + Facebook MCP V1

Stato: integrazione isolata, NO LIVE WRITE. Non sostituisce ancora i workflow attivi.

Upstream MIT, versioni bloccate:
- https://github.com/ghassenbrg/graphpost/tree/157753f7d4dd4a90ebec6745b68e3b665586e61d
- https://github.com/tannht/facebook-mcp/tree/d38f5e3fb69993f7e9b100263eff2b46737c9f96

GraphPost: Facebook._reel esegue start/upload/finish, poi _set_cover; il suo _set_cover
cattura GraphError e lascia il fotogramma automatico. Facebook._video per i file locali
passa il JPG come multipart thumb a graph-video. route() converte oltre 90s in video.
Facebook MCP: get_scheduled_posts, get_recent_posts; write tools non registrati in
FB_MCP_READ_ONLY=1; il client non offre parametro thumbnail. Non utilizzare
publish_video upstream come fallback automatico.

Scelta V1:
- Testare la compatibilità dei due client fissati senza token reali e senza rete Meta.
- GraphPost prepara la rotta esplicita e il formato del post. Il nostro adapter
  rifiuta conversioni implicite e cover assenti.
- Facebook MCP solo lettura per audit; non avviarlo con le autorizzazioni di scrittura.
- Non pubblicare se manca prova di diritti, autorizzazione, SHA, QA, copertina, orario
  o riconciliazione dei duplicati. Non riusare automaticamente un'operazione incerta.
- Simberg 118,85s: Page Video via /videos è candidato documentato, non un Reel API
  confermato. Non accorciare l'MP4 e non aggirare i limiti. Il suo MP4 social privato
  e JPG sono in artvision-studio-private/facebook-staging/20261125/.
- Il trasferimento R2 -> runner richiede ancora credenziale di lettura privata.
  Non inserire media, credenziali, URL firmati o token nel repository pubblico.
- Nessun nuovo servizio a pagamento, cron o pubblicazione in V1.
- Prima dell'uso reale: prova source checksum, draft privato, conferma thumbnail
  preferita e confronto visivo con JPG, schedule readback in Europe/Rome;
  una bozza non è una programmazione. Mantenere Zernio come opzione indipendente.

Uso locale (Linux/Python 3.12): installare le revisioni fissate in requirements.txt
in un venv isolato. Eseguire python -m unittest discover -s integrations/facebook_open_source -p 'test_*.py'.
Il workflow CI non riceve token Meta, R2 o Zernio. È una verifica offline del comportamento
applicativo, non prova di pubblicazione reale.
