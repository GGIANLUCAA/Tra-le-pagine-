# DSH Remote — installazione operativa da Android

Aggiornato 14 dicembre 2026. Non sono stati creati server né attivate spese.

## Release verificata
- Docker build e preflight completati: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/49243148790.
- Il test verifica compilazione, configurazione, sintassi e rifiuto di avvio senza volume, non persistenza su un hosting reale né connessione Tailscale/Android.
- AI reale su runner: https://github.com/GGIANLUCAA/Tra-le-pagine-/actions/runs/49241809199.
- Provider DeepSeek proprietario: configurazione disponibile, chiave e saldo non verificati, budget massimo non implementato.

## Hosting: scelta e condizioni
Northflank Developer Sandbox: https://app.northflank.com/
Documenti: https://northflank.com/docs/v1/application/billing/pricing-on-northflank e https://northflank.com/docs/v1/application/databases-and-persistence/add-a-volume.
Piano di test, non produzione commerciale. Richiede metodo di pagamento. Non è confermato che volume e tutte le risorse necessarie siano inclusi gratis nell'account. Non procedere se il preventivo non è zero o se richiede upgrade.
Alternativa Google Cloud: https://cloud.google.com/free. E2-micro e 30 GB standard disk entro le quote e regioni ammesse; rete, IPv4 e servizi extra possono costare. RAM da verificare. Non attivare senza conferma.

## Parametri da usare nella dashboard Northflank
- Progetto: dsh-remote-pilot, Developer Sandbox.
- Servizio: combined build/deployment, una replica.
- Repository: GGIANLUCAA/Tra-le-pagine-
- Branch: artvision/nonstop-curator-pilot-20261213
- Dockerfile path: /deploy/dsh-remote/Dockerfile
- Docker build context: /deploy/dsh-remote
- Disattivare CI/CD automatico se disponibile.
- Compute: massimo incluso nel piano a costo zero; verificare RAM e preventivo.
- Volume persistente: /data, dimensione minima consentita entro quota gratuita. Non usare filesystem effimero.
- Non configurare porte pubbliche, dominio pubblico, healthcheck HTTP pubblico, Funnel o accesso anonimo.
- Configurare una chiave Tailscale non riutilizzabile/non effimera tramite secret TS_AUTHKEY (mai in GitHub o chat). HTTPS e MagicDNS nella tailnet privata. Verificare che il piano Tailscale sia adatto all'uso. Non attivare piani a pagamento.
- Dopo avvio verificare stato stabile e endpoint privato. Se il server non si avvia, controllare log privati e non pubblicare token.

## Android e DeepSeek
Tailscale Android: https://tailscale.com/download/android
DSH Mobile: https://github.com/mrbeandev/dsh-app/releases/latest
Aprire DSH Mobile, Connect a server remoto, indirizzo HTTPS privato e token DSH dai log del servizio. Non scegliere Run on This Device. Compatibilità app con Harness 0.3 ancora da verificare.
Nel server autenticato Settings > Models > DeepSeek API, inserire la chiave privata già in possesso del proprietario solo dopo autorizzazione. Prima controllare il saldo su https://platform.deepseek.com/. Nessun acquisto e nessuna richiesta di inferenza a pagamento senza budget concordato. La ripartenza è impostata su ask finché il limite di spesa non è definito.

## Gate prima di attivare i progetti reali
1. Avvio stabile e consumo risorse compatibile con piano.
2. Autenticazione privata Android, persistenza dopo riavvio del container.
3. Saldo e budget DeepSeek, test minimo autorizzato.
4. Primo progetto privato a sola lettura e un incarico limitato.
5. Autonomia per progetto solo dopo verifica degli strumenti e dei gate di autorizzazione. Nessuna pubblicazione social automatica, cron nuovo o accesso a credenziali non necessarie.

ChatGPT Plus e chat esistenti non sono collegate. Questo kit non elude quote o controlli.
