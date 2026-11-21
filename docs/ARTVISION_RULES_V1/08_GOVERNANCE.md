# Cambiare le regole senza rovinare ciò che funziona
**Principio:** *un messaggio non è automaticamente una regola permanente*. Esempio, feedback su una singola opera, esperimento e norma globale sono cose diverse.

## Stati delle modifiche (espliciti)
- `IDEA`: discussione, osservazione o domanda; **non applicare** a nuovi video.
- `PROPOSED`: proposta documentata, con ambito (una scena / opera / formato / globale), motivazione, rischio e compatibilità; **non attiva**.
- `TRIAL_APPROVED`: proprietario ha autorizzato SOLO un confronto/provino su slot/epoca/credito specifico. Non generalizzare.
- `TESTED`: prova reale con asset, MP4 e QA; non è ancora approvazione artistica o generale.
- `APPROVED`: proprietario approva espressamente la regola + **ambito** + data/versione, dopo confronto se necessario. Solo questa cambia il profilo attivo.
- `REJECTED` o `SUPERSEDED`: non usare come preset per nuove produzioni; conserva per audit e recupero.

## Protocollo di cambiamento
1. Ricevi feedback: registra parole esatte, contesto (opera e versione), problema concreto e impatto. Chiediti se la richiesta riguarda solo quel video, un nuovo esperimento o l'intera serie.
2. Se non esplicitamente generale, **default = correzione locale/proposta**, non modificare la serie intera. "Mi piace" approva quel risultato, non ogni numero di scene.
3. Classifica: hard gate / profilo / scelta artistica / QA. Evita di convertire la libertà di regia in una formula numerica.
4. Valuta collisioni con V25, V345, design approvato, diritti, voci, master, costi e gli altri format. Se una regola storica è superata, annota **sostituisce solo nell'ambito X** senza cancellarla.
5. Prepara una scheda `10_CHANGE_TEMPLATE.md`. Per variazioni artistiche: **una modifica importante alla volta**, confronto A/B di due video o segmenti reali sullo stesso obiettivo, review registrata.
6. Cambio approvato: versione incrementale, changelog, snapshot backup/commit/tag, test di regressione, passaggio esplicito a `APPROVED`, update documenti DI QUEL formato e router, mai salti silenziosi.
7. Rigetto/regressione: rollback dai riferimenti salvati, senza cancellare asset, approvazioni, audio o licenze storiche. Nessuna pubblicazione automatica di prove.
8. Ogni nuova chat/agente legge prima il profilo attivo: **non applicare proposte** soltanto perché scritte in un documento.
9. Le automazioni devono usare un **manifest versionato approvato** (quando realmente integrato). Un Markdown e un PR da soli non modificano i renderer. Non proclamare l'integrazione senza test del codice effettivo.

## Compatibilità
- Una proposta `global` richiede approvazione esplicita per tutta la serie; una `episode` non contamina gli altri episodi.
- Se c'è conflitto tra indicazioni approvate, preferire la più recente **nello stesso ambito**, fatta salva sicurezza/diritti. Se incerto, stato `RULE_CONFLICT`, blocca solo il punto relativo.
- Casi di controllo: Gacrux storico vs **Marco Romeo per nuovi Critico**, titolo finale **Critico V345** ma NON Cinema, Museum V334 scenografico dichiarato ma non falsamente autentico, 8K solo se sostenibile, Vidu mai per default.
