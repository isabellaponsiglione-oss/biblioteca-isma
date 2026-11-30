# Biblioteca ISMA — Registro cumulativo di sviluppo
Aggiornamento: 30 novembre 2026 | Versione di riferimento: 0.4.4 | Perimetro 0.4.5 approvato

## Metodo
🟢 Collaudato; 🔵 implementato ma non completamente verificato; 🔴 anomalia; 🟠 miglioramento; ⚪ da implementare o verificare.
Il registro ricostruisce i requisiti e gli esiti riferiti durante il progetto; non costituisce una certificazione tecnica. Aggiornare a ogni release, conservando requisiti, anomalie e risultati dei test. Non usare dati reali prima della validazione di sicurezza e delle autorizzazioni organizzative.

## 1. Architettura e accesso
- 🟢 Accesso Streamlit via browser, senza installazioni locali; connessione Supabase PostgreSQL.
- 🟢 Autenticazione operatori e connessione con ruolo applicativo limitato: verificati accesso e operazioni ordinarie.
- 🔵 Tre account operatori con pari permessi; verificare sessioni, revoca e accessi simultanei.
- 🔵 Permessi database e policy: verifiche parziali; verificare RLS effettiva, ruoli, privilegi, segreti e accessi indiretti.
- ⚪ Validare hosting, sostenibilità dei limiti gratuiti, rete proxy e autorizzazione al trattamento dei dati.

## 2. Catalogo monografie
- 🔵 Collocazione univoca, maiuscole automatiche; numero inventario univoco; distinguere inventario del registro e numero SBN. Verificare vincoli e casi storici.
- 🔵 Gestione copie e volumi, suffissi (es. G-120-001), conservazione dei codici originali; verificare casi multipli e collocazioni condivise autorizzate.
- 🔵 Inserimento, modifica, ricerca autore/titolo/collocazione/ISBN, disponibilità e numero copie; regressione completa da effettuare.
- ⚪ Ricerca con autocompletamento, Dewey completa, filtro disponibile/in prestito.
- ⚪ Apertura diretta della scheda dai risultati, senza selezione ridondante da menu.
- ⚪ Importazione metadati da ISBN, con controllo prima del salvataggio.

## 3. Catalogo periodici
- 🔵 Testate con codice univoco RIV-xxx; fascicoli con collocazione automatica e progressivo continuo; articoli con progressivo univoco per fascicolo. Verificare generazione e vincoli in concorrenza.
- 🔵 Schede testata, fascicolo e articolo, modifica e spoglio; stato conservazione, note e disponibilità.
- 🟢 Campo Prestabile, stato Solo consultazione, esclusione dai prestiti.
- 🟢 Stato In prestito e ripristino Disponibile dopo restituzione.
- ⚪ Navigazione ad albero Testata → Fascicoli → Articoli, con consultazione e inserimento contestuali.
- ⚪ Apertura diretta delle schede dai risultati.

## 4. Prestiti
- 🟢 Fascicoli: scadenza 7 giorni, registrazione, rinnovo 7 giorni, restituzione, storico, blocco doppio prestito sequenziale.
- 🔵 Monografie: prestito ordinario a 30 giorni, gestione disponibilità e restituzione; restituzione confermata, rieseguire regressione completa.
- 🔴 Rinnovo monografia: segnalati 15 giorni invece di 30; export riferito al test mostra 30 giorni effettivi. Riprodurre e diagnosticare prima di modificare la logica. Rinnovo dalla scadenza precedente.
- 🔴 Ricerca risorsa e utente dipendenti: requisito già concordato e non recepito. Mostrare risultati indipendentemente, con messaggi distinti e diciture specifiche per monografia/fascicolo.
- ⚪ Ricerca fascicolo anche per identificativi pertinenti; verificare numero/anno e collocazione.
- ⚪ Prestito, rinnovo e restituzione direttamente dalle schede monografia e fascicolo, mantenendo sincronizzata la sezione Prestiti.
- ⚪ Visualizzare prestito attivo, utente e scadenza nella scheda risorsa; gestire più copie e impedire prestito delle risorse non prestabili.
- 🔵 Ricerca prestiti attivi senza utente obbligatorio, modifica scadenza e storico completo: verificare tutti i casi.
- 🟠 Verificare aggiornamento immediato della scadenza quando cambia la data iniziale.
- ⚪ Promemoria email prima e dopo scadenza da casella dedicata; definire cadenza, destinatari e protezione dati.

## 5. Utenti
- 🔵 Cognome, Nome, Tipologia utente, Recapiti, Note; ricerca, inserimento, modifica, eliminazione con tutela dello storico.
- 🟢 Storico nella scheda utente, inclusi fascicoli e prestiti conclusi.

## 6. Inventari e importazione
- 🔵 Anteprima Excel senza scrittura sul database, rilevazione anomalie, correzioni, conferme e rinvii, salvataggio decisioni e riesame.
- ⚪ Importazione definitiva dei circa 25.000 record, con prova su campione, controllo duplicati, transazioni, rapporto errori e possibilità di ripristino.
- Conservare tutti i fogli inventariali pertinenti; escludere scarichi, segnalare fogli non riconosciuti senza scartarli silenziosamente.
- Lettera D: 1.709 record dopo rimozione di 4 duplicati; 153 segnalazioni e 1.556 senza avvisi locali secondo il precedente lavoro. Riesaminare D-080, D-293, D-747, D-739, D-787-25, D-1231, D-1544. Lettera A: 168 record nei due fogli pertinenti secondo il precedente lavoro. Numeri da riconfermare sui file originali prima dell'importazione.

## 7. Etichette
- 🟠 Etichette dorso e interno, selezione multipla collocazioni, impaginazione su fogli preimpostati: verificare dimensioni, allineamento e inclusione registri pertinenti con stampa di prova.

## 8. Export Excel
- 🟢 Generazione archivio completo su piccolo dataset: sei fogli e 17 registrazioni (2 monografie, 2 testate, 2 fascicoli, 2 articoli, 3 utenti, 6 prestiti), secondo esito del collaudo riferito.
- 🔵 Collegamenti gerarchici, codici, prestiti conclusi e attivi: esito riferito positivo; riconfermare sul file e su dataset più ampio.
- 🔴 Nome file ancora v040; aggiornare versione e data.
- 🔴 Includere Prestabile nel foglio Fascicoli e tipologia risorsa nel foglio Prestiti.
- 🟠 Date Excel native, intestazioni uniformi, indicatore elaborazione, prestazioni e stato prestito esplicito (proposta).
- ⚪ Test export selettivo e su grandi volumi; protezione da formule in testi importati.
- L'export non sostituisce il backup PostgreSQL.

## 9. Interfaccia
- 🔵 Ordine menu: Catalogo monografie, Catalogo periodici, Prestiti, Utenti; sezioni accessorie mantenute.
- 🟠 Caratteri leggibili, conferme salvataggio/modifica, messaggi di errore specifici; verifica trasversale.
- 🔴 Allineare tutte le diciture di versione e la pagina Informazioni alle funzionalità effettive.

## 10. Sicurezza e messa in esercizio — bloccanti
- ⚪ Test simultanei con tre operatori, doppio prestito fascicolo e ultima copia monografia, modifica copie e disponibilità durante prestito.
- 🔵 Vincoli database: riferimento esclusivo monografia/fascicolo e indice univoco prestito attivo fascicolo introdotti; verificare enforcement complessivo, non prestabilità e integrità dello storico.
- ⚪ Validare privilegi, RLS, sessioni, gestione credenziali (inclusa rotazione credenziali esposte), audit, protezione dati personali e autorizzazioni istituzionali.
- ⚪ Backup PostgreSQL e prova effettiva di ripristino; definire frequenza e conservazione.
- ⚪ Test carico e importazione, procedure operative e formazione operatori.

## 11. Perimetro approvato per 0.4.5 — da implementare e collaudare
- ⚪ Schede dettagliate pop-up per monografie, testate, fascicoli, articoli e utenti, accessibili direttamente da ogni risultato senza selezione ridondante.
- ⚪ Consultazione iniziale in sola lettura; modifica esplicita, eliminazione con conferma e tutela dello storico; messaggi di esito; conservazione della ricerca e aggiornamento dei risultati.
- ⚪ Monografie e fascicoli: prestito, restituzione, rinnovo, storico e dati dei prestiti attivi nella scheda; gestione copie multiple e sola consultazione; sincronizzazione con Prestiti.
- ⚪ Testate: visualizza/aggiungi fascicoli; fascicoli: visualizza/aggiungi articoli; articoli: accesso al fascicolo; utenti: prestiti attivi e storico.
- ⚪ Albero espandibile Testata → Fascicoli → Articoli, apertura schede per nodo, inserimento contestuale con riferimenti e progressivi automatici, conservazione espansioni, ricerca trasversale.
- 🔴 Ricerche indipendenti risorsa/utente, messaggi distinti, etichette contestuali e ricerca fascicoli per anno/numero/collocazione.
- 🔴 Diagnosi rinnovo monografia: mostrare scadenza precedente e nuova; verificare incremento esatto di 30 giorni (7 per fascicoli).
- 🔴 Export: versione/data, Prestabile, tipologia risorsa, date native, stato prestito, intestazioni, indicatore elaborazione.
- 🔴 Allineare diciture versione e Informazioni.
- ⚪ Regressione delle funzionalità esistenti, incluse anteprima inventari e ISBN già presente come funzione da verificare.
- Fuori perimetro: importazione definitiva, ampliamento ISBN, Dewey completa, revisione etichette, promemoria email. Nessun requisito eliminato.
- Sicurezza, backup, concorrenza e autorizzazioni restano bloccanti prima dei dati reali. Nessuna modifica schema prevista per la sola navigazione; da verificare.

## 12. Storico sintetico
- 0.2.2: deploy, menu, controlli unicità, account operatori.
- 0.3.0: ricerca e richieste apertura schede, Dewey e utenti.
- 0.4.0–0.4.1: modifica schede, fascicoli, prestiti, etichette; richieste albero e promemoria.
- 0.4.2–0.4.3: anteprima inventari e gestione decisioni.
- 0.4.4: prestiti fascicoli e collaudo ordinario, export; anomalie sopra riportate.

- 0.4.5: perimetro approvato; implementazione e collaudo ancora da completare.
