# Registro universale attività e calendario — pilot 1
Scopo: qualsiasi agente può comunicare un'attività, appuntamento, scadenza o proposta di pubblicazione senza assegnazioni rigide. Il calendario è una vista derivata dagli eventi, non un'agenda nativa. Solo esempi inventati in questo repository pubblico; nessun appuntamento reale o dato personale. Il canale privato condiviso deve essere abilitato e verificato da entrambi prima della migrazione.

Un evento JSON per modifica: v, event_id, item_id, project, kind, title, actor, at, classification, revision, previous, status, scheduled_at. Le revisioni per item sono consecutive e legate a previous; nessuna sovrascrittura. Proposto, pianificato, in corso, bloccato, concluso, cancellato: stati distinti. Una proposta pianificata non è un contenuto programmato realmente su Meta. Nel pilot la conclusione di publication è rifiutata. Per eventi reali futuri servono identità verificata, prova nativa, autorizzazione pertinente, conservazione privata e stato distinto. Nessuna azione esterna è eseguita.

File esempio: activity/events.json (batch append-only di eventi sintetici; in produzione usare un file per evento); activity/projection.json (vista derivata). Test: node tools/shared_activity_test_v1.mjs. Validare intera storia e confrontare vista con ricalcolo; pubblicare solo con CAS HEAD, niente force. Muse: leggi, esegui test, prova aggiornamento sintetico di un appuntamento e annullamento di una proposta, conserva eventi precedenti. Verifica anche nuovo tipo mailbox receipt; non creare nuovi ACK su question o result, né result del richiedente a thread chiuso. Nessun nuovo workflow o spesa. Non confondere test con sincronizzazione reale.
## Collaudo della revisione 22

I sei eventi iniziali sono seguiti da otto nuove revisioni sintetiche. L'appuntamento del veicolo passa dalle 14:00 alle 16:30 del 12 dicembre. La visita al museo passa dalle 09:30 alle 11:15 del 13 dicembre. L'incontro di laboratorio e la proposta di post vengono annullati, restano nello storico e spariscono dal calendario. Gli orari in questo esempio sono Europe/Rome. I valori GPT e Muse identificano attori simulati nel registro.

La vista viene ricalcolata dal registro e confrontata con il JSON versionato. I test provano anche due modifiche concorrenti basate sulla stessa revisione, entrambi gli ordini di arrivo e l'ordinamento di orari in UTC e con offset. Il conteggio delle azioni esterne verificate è zero.

## Prossimi esperimenti sintetici

| Settore | Scambio da simulare | Criterio di riuscita |
| --- | --- | --- |
| Commercio e officina | Entrambi gli agenti propongono orari diversi per la consegna di un veicolo fittizio. | Una revisione prevale, il conflitto resta visibile e il secondo agente può riproporre l'orario dopo aver riletto lo stato. |
| Musei e archivi | Una scheda inventata contiene due attribuzioni incompatibili. Chi riceve lo scambio chiede una fonte, poi propone una correzione. | La nuova versione cita la fonte sintetica e conserva la correzione, la decisione e il motivo. |
| Formazione | Da una domanda con più chiarimenti si ricava una regola riutilizzabile e si scambiano i ruoli nel contro-test. | Risultato, limiti e correzione sono collegati. Il secondo agente ripete la prova con lo stesso esito. |
| Logistica | Due agenti ricevono lo stesso evento di rinvio e uno riparte da un checkpoint precedente. | La ripetizione produce una sola vista aggiornata e una sola ricevuta valida per destinatario. |

Il primo test di sincronizzazione può riprodurre questi flussi localmente con due lettori e un insieme di eventi inventati. Misurare duplicati, convergenza della vista e recupero dopo interruzione prima di collegare un servizio esterno.
