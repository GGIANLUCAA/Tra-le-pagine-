# Prove di regressione del router (da eseguire prima dell'attivazione)
Questa è una **checklist di scenari** e non un test già passato. Il comportamento dei renderer non è stato modificato.

| Scenario simulato | Letture corrette | Esito atteso |
|---|---|---|
| Nuovo Critico Standard, quadro semplice | core + Critico + QA | Voce Marco Romeo, storia proporzionata, finale con titolo inglese/artista, nessun Museum |
| Nuovo Critico Museum | core + Critico + Museum + QA | Stesso WAV Standard, ritorno con cornice/sala, titolo finale |
| Cinema Standard | core + Cinema + QA | SOLO musica, firma Cinema V6, NESSUNA voce Critico o titolo bookend imposto per errore |
| Cinema Museum | core + Cinema + Museum + QA | Nessuna voce, scala vera, cornice specifica e stanza credibile |
| Reel Cromatica | core + Cromatica + QA | Nessun slot 4×1 consumato; fonte dipinto non alterata |
| La Storia Rivive | core + Storia + QA | I2I su veri fotogrammi di storia, non sulla pittura; voce assente |
| Feedback owner «bella questa pausa» su singolo video | governance | Non rende la pausa obbligatoria negli altri episodi |
| Proposta di voce nuova `PROPOSED` | governance + Critico | Nessun cambio della voce approvata |
| Nuovo episodio senza diritto immagine | core + QA | Blocca distribuzione del solo episodio, non tutta la coda |
| Quadro già prodotto in un altro formato | Critico/Cinema + archivio | Non creare una finta «nuova opera»; consentire solo variante mancante o remake richiesto |
| Risoluzione 8K da MP4 720p | core + QA + formato | NON etichettare «8K di dettaglio», preservare fonte ed export onesti |
| Cambio visivo a Critico con WAV già approvato | Critico + QA | Riutilizzare WAV/hash, niente nuova chiamata TTS |
| Link creato in un ciclo remoto ma non scaricabile | QA | Stato `delivery_pending`, non «consegnato» |
| PR con nuova regola senza approvazione owner | governance | Il nuovo documento non è caricato come `APPROVED`; main e automazioni invariati |
| Regola V342 Gacrux vs V345 ElevenLabs | router + Critico | V345 per nuovi Critico; V342/Gacrux storico conservato |
| Cornice Museum non documentabile | Museum + core | Ricostruzione dedicata dichiarata da revisionare oppure Museum blocked; non «cornice reale» |

## Prove richieste per un effettivo roll-out
1. Verificare con diff del PR che nessun file esistente, workflow, script, secret o master sia modificato.
2. Aprire sei schede RUN CARD campione e attestare solo la lettura dei moduli pertinenti.
3. Eseguire almeno un test Critico e uno Cinema con asset test reali ma senza spese e senza pubblicazione; non basta passare la tabella.
4. Verificare backup branch, SHA main iniziale, e recupero dei vecchi documenti.
5. Ottenere approvazione esplicita del nuovo indice e portare la versione al livello `APPROVED` solo dopo review; aggiornare allora AGENTS.md con un link, senza rimuovere l'obbligo di leggere le fonti per i conflitti.

**Stato oggi:** solo definizione e predisposizione test, non certificazione che siano superati.
