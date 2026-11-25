# Facebook Autopilot — pianificazione offline

Modulo `tools/meta_social_daily_plan.cjs`: riceve candidati già ordinati editorialmente, giorno Europe/Rome esplicito, Pagina, registro completo e stato account verificato. Limite 1–3, predefinito operativo proposto 3. Se non ci sono prove sufficienti, produce meno o zero candidati; non riempie i posti con duplicati. Conta pubblicati e programmati per giorno; blocca qualsiasi invio della stessa Pagina con esito incerto o in corso, anche del giorno precedente. La pausa blocca tutto. Non chiama Meta e non salva dati: `PLANNED_NOT_SCHEDULED` non significa programmato su Facebook.

Test: `node tests/meta-social-daily-plan.test.cjs` (18 unit test con gate simulato), `node tests/meta-social-candidate-gate.test.cjs` (30 fixture sintetiche). Nessuna automazione CI nuova.

Resta da implementare adattatore dossier privato esistente, verifica evidenze reali, registro privato persistente con lock atomico, riconciliazione dei post Meta e degli invii manuali, stato account, API e test end-to-end. Non salvare token, dossier privati o registro in questo repo pubblico. Non abilitare cron, POST Meta o deploy prima di verifica autorizzazioni e consenso di attivazione. App Meta Developers ancora bloccata; nessuna pubblicazione.
