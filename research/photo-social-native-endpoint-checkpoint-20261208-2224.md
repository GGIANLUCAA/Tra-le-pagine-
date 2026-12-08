# Photo social — checkpoint operativo 2026-12-08

## Nuova strada verificata
Zernio accounts_get_account_posts (lettura live dalla piattaforma, compresi post creati fuori Zernio) è disponibile per l'account Facebook owner verificato. Il percorso list_posts è insufficiente come inventario nativo. Il nuovo endpoint restituisce mediaType, ID, createdTime e pagination; terminare solo con hasMore=false, deduplicare ID, conservare unknown quando identità/opera non riconciliate. Confronto fresco con baseline storica effettuato: rilevate differenze; non considerare baseline come attuale. I conteggi, gli ID e i testi nativi non sono inseriti in questo checkpoint pubblico.

## HOLD
La paginazione del feed pubblicato non equivale a verifica indipendente Meta published_posts e scheduled_posts; il calendario futuro e il ledger video/runtime completo non sono riconciliati. mediaType non certifica identità dell'opera; classificazione carousel non implica album fotografico. R2 owner review e ricevuta privata non aggiornate; nessuna attestazione di readback. Non riprogrammare i post del run 47894027843. Release disabilitata, nessuna pubblicazione, nessun acquisto o modifica a impostazioni/master.

## Prossimo passo
Unire risultati live Zernio (paginati) a Meta published/scheduled e ledger runtime, poi piano privato V72 con owner review esatta, verifica diritti/byte e scrittura/readback solo dopo verifica completa. Nessun dato nativo in GitHub pubblico.
