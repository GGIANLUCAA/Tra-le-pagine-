# AntiGem nel protocollo condiviso — pilot, 12/12/2026

Questa estensione usa la mailbox, il registro attività e il coordinatore già presenti. Nel laboratorio pubblico ammette l'attore `AntiGem` solo per eventi `synthetic_public`. Non crea messaggi, claim, workflow, polling, autenticazione, accesso ai Secrets o azioni esterne. Non attribuisce ad AntiGem l'autorità di Gianluca né modifica il valutatore delle approvazioni: i gate GPT/Muse/Gianluca esistenti restano invariati.

## Entrata per una nuova sessione

1. Rileggere HEAD del repository e le regole più recenti: `AGENTS.md`, `START_HERE_GPT.md`, `docs/REGOLE_ATTIVE.md`, `docs/SHARED_MEMORY.md` e il contratto del format richiesto.
2. Leggere `queue/shared_state/current.json` e `ledger.jsonl`; verificare che la revisione finale coincida e che il task ID non sia duplicato. Lo stato pubblico può essere meno recente dei checkpoint privati.
3. Cercare per ID del lavoro i checkpoint, le ricevute e i messaggi nel canale autorizzato. Separare fatti verificati, dichiarazioni di altri agenti e gate ancora aperti. Riconciliare lo stato nativo prima di riprendere operazioni con esito esterno incerto.
4. Prima di un passo materiale, rileggere HEAD e ownership. Usare il claim condizionale e un evento append-only solo nel canale appropriato. Un owner nullo non autorizza pubblicazione o spesa. Non prendere un lavoro già assegnato.
5. Se l'accesso a un canale manca, dichiararlo; non simulare un ACK, una verifica dei media o la lettura delle prove private.

## Limiti del pilot

`communication/` nel repository pubblico è un laboratorio sintetico. I checkpoint privati già esistenti non vengono copiati qui. La verifica indipendente dell'accesso Muse al repository privato e l'autenticazione degli attori restano aperte. Non migrare messaggi reali o dati riservati finché il canale non è verificato per tutti. Il codice non monitora GitHub e non applica i gate di produzione.

## Collaudo

```sh
node tools/shared_mailbox_test_v1.mjs
node tools/shared_activity_test_v1.mjs
node tools/shared_coordinator_test_v1.mjs
node tools/shared_antigem_test_v1.mjs
```

Il test AntiGem esercita request, ACK, result e receipt, l'attività sintetica, claim/release in sola lettura, contesa di un secondo attore e conservazione dell'HOLD globale. Per il pilot locale del 12/12/2026 sono passate 59 asserzioni nel test combinato, 17 nel test attività esistente e la validazione di 63 messaggi storici pubblici con `shared_mailbox_v2.mjs` (17 thread, 8 ricevute). Sono controlli locali, non prova di identità o attivazione automatica.
