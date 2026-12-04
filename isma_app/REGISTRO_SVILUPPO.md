# BIBLIOTECA ISMA
## Registro permanente dei requisiti, dello sviluppo e del collaudo

Revisione del registro: 1.2
Data: 4 dicembre 2026
Versione attuale dell'applicazione: 0.4.5
Prossima versione: 0.4.6 — candidata al collaudo, non pubblicata
Ambiente: COLLAUDO

## 1. FINALITÀ DEL REGISTRO

Questo documento costituisce il riferimento permanente per lo sviluppo
del gestionale Biblioteca ISMA.

Contiene i requisiti funzionali, le decisioni progettuali, gli esiti
dei collaudi, le anomalie e le funzionalità ancora da implementare.

Nessun requisito deve essere eliminato o modificato senza una
decisione esplicita e documentata.

## 2. LEGENDA DEGLI STATI

- 🟢 Implementato e collaudato
- 🔵 Implementato, da collaudare
- 🟠 Implementato, da correggere o migliorare
- 🔴 Errore bloccante
- ⚪ Da implementare

Gli stati riportati nella prima revisione sono ricostruiti sulla base
dei collaudi precedenti e devono essere consolidati mediante verifica
del codice e ulteriori test.

## 3. ARCHITETTURA DEL SISTEMA

- Interfaccia: Streamlit
- Database: Supabase / PostgreSQL
- Repository: GitHub
- Hosting: Streamlit Cloud
- Operatori previsti: 3
- Lingua dell'interfaccia: italiano
- Patrimonio monografico previsto: circa 25.000 volumi
- Gestione integrata di monografie, periodici, articoli e prestiti

L'applicazione deve essere utilizzabile tramite browser, senza
installazione di software sulle postazioni degli operatori.

L'ambiente attuale non è autorizzato per dati personali reali
o riservati. Utilizzare esclusivamente dati di prova.

## A. ARCHITETTURA E SICUREZZA

| ID | Requisito | Stato |
|---|---|---|
| A01 | Applicazione web senza installazione locale | 🟢 |
| A02 | Database centralizzato Supabase | 🟢 |
| A03 | Hosting Streamlit Cloud | 🟢 |
| A04 | Repository GitHub | 🟢 |
| A05 | Autenticazione individuale degli operatori | 🟢 |
| A06 | Medesimi permessi per i tre operatori | 🔵 |
| A07 | Connessione con ruolo a privilegi limitati | 🟢 |
| A08 | Operatività contemporanea dei tre operatori | ⚪ |
| A09 | Protezione complessiva del database | 🔵 |
| A10 | Backup automatico | ⚪ |
| A11 | Procedura di ripristino e relativo collaudo | ⚪ |
| A12 | Registro delle operazioni degli utenti | ⚪ |
| A13 | Validazione sicurezza e trattamento dati | ⚪ |
| A14 | Verifica limiti gratuiti, sostenibilità hosting e proxy | ⚪ |
| A15 | Verifica RLS, revoca sessioni, accessi indiretti e rotazione credenziali esposte | ⚪ |

### Prescrizioni

- Non inserire credenziali nel codice sorgente.
- Conservare i segreti esclusivamente nelle configurazioni protette.
- Impedire accessi non autorizzati al database.
- Verificare i permessi effettivi e le politiche di sicurezza.
- Verificare la gestione delle operazioni simultanee.
- Predisporre backup e ripristino verificabili.
- L'esportazione Excel non costituisce un backup del database.
- Acquisire le necessarie autorizzazioni dell'Amministrazione
  prima dell'utilizzo operativo.

## B. GRAFICA E USABILITÀ GENERALE

| ID | Requisito | Stato |
|---|---|---|
| B01 | Interfaccia interamente in italiano | 🟠 |
| B02 | Grafica professionale, moderna e uniforme | 🟠 |
| B03 | Caratteri di dimensioni adeguate | 🟠 |
| B04 | Menu laterale organizzato per funzioni | 🟢 |
| B05 | Risultati delle ricerche in formato tabellare | 🟠 |
| B06 | Apertura delle schede dettagliate in popup | 🟢 |
| B07 | Schede compatte, senza scorrimenti eccessivi | 🟠 |
| B08 | Pulsanti operativi anziché selettori circolari | 🟠 |
| B09 | Eliminazione degli ID tecnici dalla visualizzazione | 🟠 |
| B10 | Campi vuoti senza diciture None o NaN | 🟠 |
| B11 | Date in formato italiano GG/MM/AAAA | 🟠 |
| B12 | Aggiornamento senza chiusura del popup | 🟠 |
| B13 | Aggiornamento automatico dei risultati | 🟠 |
| B14 | Miglioramento della velocità di risposta | 🟠 |
| B15 | Messaggi di errore chiari e non tecnici | 🟠 |
| B16 | Conferma delle operazioni irreversibili | 🟢 |
| B17 | Indicazione coerente della versione corrente | 🟠 |

| B18 | Apertura diretta dai risultati, senza selezione ridondante; sola lettura iniziale e modifica esplicita | 🟠 |

### Prescrizioni grafiche

La revisione grafica deve interessare tutta l'applicazione,
non soltanto singole pagine.

- Ridurre gli spazi inutilizzati.
- Utilizzare campi affiancati quando opportuno.
- Rendere le schede più compatte e leggibili.
- Organizzare i dati per gruppi logici.
- Utilizzare tabelle ordinate e comprensibili.
- Eliminare le intestazioni tecniche del database.
- Utilizzare pulsanti chiaramente riconoscibili.
- Mantenere aperta la scheda dopo modifica, prestito,
  rinnovo e restituzione.
- Aggiornare automaticamente i dati visualizzati.
- Conservare i criteri di ricerca durante le operazioni.
- Utilizzare messaggi di conferma e di errore in italiano.

## C. CATALOGO MONOGRAFIE

| ID | Requisito | Stato |
|---|---|---|
| C01 | Gestione di circa 25.000 monografie | 🔵 |
| C02 | Inserimento di nuove monografie | 🟢 |
| C03 | Ricerca per titolo | 🟢 |
| C04 | Ricerca per autore | 🟢 |
| C05 | Ricerca per collocazione | 🟢 |
| C06 | Ricerca per inventario e ISBN | 🟠 |
| C07 | Ricerca avanzata per combinazione di campi | 🟠 |
| C08 | Collocazione automaticamente in maiuscolo | 🟢 |
| C09 | Controllo dell'univocità degli inventari | 🟢 |
| C10 | Gestione delle collocazioni condivise legittime | 🟠 |
| C11 | Distinzione numero di registro e inventario SBN | 🟠 |
| C12 | Gestione delle copie e delle opere in più volumi | 🟠 |
| C13 | Recupero dei dati bibliografici tramite ISBN | 🔵 |
| C14 | Classificazione decimale Dewey | 🟠 |
| C15 | Consultazione delle tavole Dewey dettagliate | ⚪ |
| C16 | Visualizzazione dello stato di disponibilità | 🟢 |
| C17 | Gestione delle risorse di sola consultazione | 🔵 |
| C18 | Modifica della scheda bibliografica | 🟢 |
| C19 | Dismissione della monografia | 🟠 |
| C20 | Blocco della dismissione con prestito attivo | 🔴 |
| C21 | Conservazione dello storico delle risorse dismesse | 🟠 |
| C22 | Storico prestiti dalla scheda della monografia | 🟠 |

| C23 | Autocompletamento e filtro disponibilità | ⚪ |
| C24 | Controllo metadati ISBN prima del salvataggio | 🔵 |

### Campi bibliografici

- Collocazione
- Numero di registro
- Inventario SBN
- Autore
- Titolo
- Editore
- Anno
- ISBN
- Numero di copie
- Classificazione Dewey
- Stato di disponibilità
- Note

Conservare i codici inventariali originali senza trasformazioni
automatiche non autorizzate.

Le collocazioni ripetute devono essere controllate distinguendo
duplicazioni erronee e collocazioni condivise legittime.

La scheda deve permettere consultazione, modifica, prestito,
rinnovo, restituzione e dismissione, secondo lo stato della risorsa.

La dismissione deve essere impedita in presenza di prestiti attivi.

## D. CATALOGO PERIODICI

| ID | Requisito | Stato |
|---|---|---|
| D01 | Anagrafica delle testate | 🟢 |
| D02 | Codice testata univoco RIV-xxx | 🟢 |
| D03 | Suggerimento automatico del successivo codice testata | 🟠 |
| D04 | Registrazione dei fascicoli | 🟢 |
| D05 | Progressivo automatico dei fascicoli | 🟢 |
| D06 | Collocazione automatica RIV-xxx-yyy | 🟢 |
| D07 | Registrazione degli articoli e spoglio | 🟢 |
| D08 | Progressivo automatico degli articoli | 🟢 |
| D09 | Collocazione automatica RIV-xxx-yyy-zzz | 🟢 |
| D10 | Collegamento testata-fascicoli-articoli | 🟢 |
| D11 | Navigazione ad albero tra i tre livelli | 🟠 |
| D12 | Apertura delle schede correlate | 🟠 |
| D13 | Ricerca autonoma di testate, fascicoli e articoli | 🟠 |
| D14 | Stato di conservazione dei fascicoli | 🟢 |
| D15 | Stato di disponibilità dei fascicoli | 🟢 |
| D16 | Indicazione prestabile/solo consultazione | 🟢 |
| D17 | Modifica delle schede | 🟠 |
| D18 | Protezione delle eliminazioni con dati collegati | 🔵 |
| D19 | Storico prestiti dei fascicoli | 🟠 |

| D20 | Inserimento contestuale di fascicoli e articoli, conservazione espansioni e ricerca trasversale | 🟠 |

### Struttura gerarchica

Testata: RIV-xxx
  Fascicolo: RIV-xxx-yyy
    Articolo: RIV-xxx-yyy-zzz

Il sistema deve suggerire automaticamente il successivo codice
disponibile anche durante la creazione di una nuova testata.

I progressivi devono essere protetti da duplicazioni, anche
in caso di inserimenti contemporanei.

Dalla scheda di una testata deve essere possibile consultare
i fascicoli collegati.

Dalla scheda di un fascicolo deve essere possibile consultare
la testata di appartenenza e gli articoli collegati.

Dalla scheda di un articolo deve essere possibile risalire
al fascicolo e alla testata.

## E. PRESTITI E RESTITUZIONI

| ID | Requisito | Stato |
|---|---|---|
| E01 | Prestito monografie per 30 giorni | 🟢 |
| E02 | Prestito fascicoli per 7 giorni | 🟢 |
| E03 | Rinnovo monografie di 30 giorni | 🟢 |
| E04 | Rinnovo fascicoli di 7 giorni | 🟢 |
| E05 | Restituzione monografie | 🟢 |
| E06 | Restituzione fascicoli | 🟢 |
| E07 | Blocco del doppio prestito sequenziale | 🟢 |
| E08 | Blocco del doppio prestito simultaneo | 🔵 |
| E09 | Esclusione dei fascicoli non prestabili | 🟢 |
| E10 | Prestito direttamente dalla scheda monografia | 🟢 |
| E11 | Prestito direttamente dalla scheda fascicolo | 🟠 |
| E12 | Rinnovo e restituzione dalle schede delle risorse | 🟠 |
| E13 | Rinnovo e restituzione dalla scheda utente | 🟢 |
| E14 | Visualizzazione dell'utente e della scadenza | 🟢 |
| E15 | Sezione generale Prestiti | 🔴 |
| E16 | Ricerca indipendente della risorsa e dell'utente | 🟠 |
| E17 | Elenco dei prestiti attivi | 🔴 |
| E18 | Individuazione dei prestiti scaduti | 🔵 |
| E19 | Storico generale dei prestiti | 🟠 |
| E20 | Modifica manuale della scadenza | 🔵 |
| E21 | Sincronizzazione tra tutte le sezioni | 🟠 |
| E22 | Protezione dello storico da cancellazioni accidentali | 🔵 |
| E23 | Promemoria email prima della scadenza | ⚪ |
| E24 | Sollecito email dopo la scadenza | ⚪ |
| E25 | Invio tramite casella email dedicata | ⚪ |

| E26 | Ricerca fascicoli per anno, numero e collocazione, messaggi distinti | 🟠 |
| E27 | Aggiornamento scadenza al cambio data iniziale | 🔵 |

### Regole operative

- Durata prestito monografie: 30 giorni.
- Durata prestito fascicoli: 7 giorni.
- Rinnovo monografie: ulteriori 30 giorni.
- Rinnovo fascicoli: ulteriori 7 giorni.
- Rinnovi dalla scadenza precedente; mostrare scadenza precedente e nuova.
- Non prestare risorse di sola consultazione.
- Non superare il numero di copie disponibili.
- Conservare integralmente lo storico dei prestiti.
- Consentire operazioni dalle schede delle risorse.
- Consentire rinnovi e restituzioni dalla scheda utente.
- Mantenere sincronizzata la sezione generale Prestiti.
- Rendere indipendenti le ricerche di utenti e risorse.
- Visualizzare chiaramente i prestiti attivi e scaduti.
- Non chiudere automaticamente i popup dopo le operazioni.

### Anomalia bloccante v0.4.5

NameError relativo alla variabile kind nella sezione Prestiti.
Riferimento rilevato durante il collaudo: riga 679.

Ripristinare l'intera sezione e verificare tutte le operazioni.

## F. GESTIONE UTENTI

| ID | Requisito | Stato |
|---|---|---|
| F01 | Inserimento nuovo utente | 🟢 |
| F02 | Nome e cognome in campi separati | 🟢 |
| F03 | Tipologia utente in sostituzione del grado | 🟠 |
| F04 | Categorie utente conformi alle richieste | 🟠 |
| F05 | Campi corso e ufficio | 🟢 |
| F06 | Telefono, email e altri recapiti | 🟢 |
| F07 | Campo note | 🟢 |
| F08 | Ricerca per nome e cognome | 🟢 |
| F09 | Elenco generale degli utenti consultabile | 🟠 |
| F10 | Modifica della scheda utente | 🟢 |
| F11 | Visualizzazione dei prestiti attivi | 🟢 |
| F12 | Storico dei prestiti individuali | 🟠 |
| F13 | Blocco eliminazione con registrazioni collegate | 🟢 |
| F14 | Gestione degli utenti non più attivi | ⚪ |
| F15 | Preferenza relativa ai promemoria email | 🔵 |

### Categorie definitive

Il menu Tipologia utente deve contenere esattamente:

1. Quadro Permanente
2. Frequentatori ISMA
3. Quadro Permanente Douhet
4. Studenti Douhet
5. Docenti Douhet
6. Altro

Non introdurre ulteriori categorie senza autorizzazione.

### Campi della scheda

- Cognome
- Nome
- Tipologia utente
- Corso
- Ufficio
- Telefono
- Email
- Altri recapiti
- Note
- Preferenza promemoria email

La sezione Utenti deve mostrare un elenco consultabile anche
in assenza di criteri di ricerca, con adeguata paginazione.

Evitare duplicazioni nella visualizzazione del nominativo.

Lo storico deve essere presentato in italiano, senza ID tecnici.

La gestione degli utenti non più attivi dovrà essere definita
senza compromettere lo storico dei prestiti.

## G. ETICHETTE

| ID | Requisito | Stato |
|---|---|---|
| G01 | Generazione etichette per il dorso | 🟠 |
| G02 | Generazione etichette inventariali | 🟠 |
| G03 | Generazione etichette per fascicoli | 🟠 |
| G04 | Ricerca delle risorse da stampare | 🟢 |
| G05 | Selezione multipla nella stessa ricerca | 🟢 |
| G06 | Selezione cumulativa da ricerche differenti | 🟠 |
| G07 | Elenco riepilogativo delle etichette selezionate | ⚪ |
| G08 | Orientamento verticale delle etichette | 🟠 |
| G09 | Dicitura Biblioteca ISMA | 🟠 |
| G10 | Riproduzione fedele dei modelli originali | 🟠 |
| G11 | Griglia per facilitare il ritaglio | 🟠 |
| G12 | Generazione PDF in formato A4 | 🟢 |
| G13 | Dimensioni e margini conformi ai modelli | 🟠 |
| G14 | Verifica fisica della stampa | ⚪ |

### Prescrizioni

Riprodurre i modelli grafici originali della Biblioteca ISMA.

Non adottare misure o formati definitivi arbitrari.

- Orientamento verticale.
- Dicitura Biblioteca ISMA.
- Griglia di ritaglio.
- Dimensioni conformi ai modelli originali.
- Selezione cumulativa delle risorse.
- Possibilità di effettuare più ricerche consecutive.
- Conservazione delle selezioni precedenti.
- Elenco delle risorse selezionate per la stampa.
- Possibilità di rimuovere una singola selezione.
- Possibilità di svuotare l'elenco.
- Generazione multipla sul medesimo foglio A4.

### Anomalie v0.4.5

Una nuova ricerca cancella le risorse selezionate in precedenza.

Le etichette non rispettano i modelli grafici originali.
L'orientamento è orizzontale anziché verticale.
Manca la dicitura Biblioteca ISMA nei modelli segnalati.
Manca una griglia adeguata al ritaglio.

Le dimensioni attuali sono provvisorie.

Prima di considerare conclusa la funzione, effettuare una
stampa di prova in scala reale.

## H. ESPORTAZIONE EXCEL

| ID | Requisito | Stato |
|---|---|---|
| H01 | Esportazione integrale del catalogo | 🔴 |
| H02 | Foglio Monografie | 🟠 |
| H03 | Foglio Testate | 🟠 |
| H04 | Foglio Fascicoli | 🟠 |
| H05 | Foglio Articoli | 🟠 |
| H06 | Foglio Utenti | 🟠 |
| H07 | Foglio Prestiti, compreso lo storico | 🟠 |
| H08 | Riferimenti comprensibili tra le entità | 🟠 |
| H09 | Intestazioni in italiano | 🟠 |
| H10 | Formattazione corretta delle date | 🟠 |
| H11 | Gestione dei fogli privi di registrazioni | 🟠 |
| H12 | Verifica della corrispondenza con il database | 🔵 |

| H13 | Nome file con versione e data | 🟠 |
| H14 | Campo Prestabile nei fascicoli; tipologia risorsa e stato nei prestiti | 🟠 |
| H15 | Indicatore elaborazione, export selettivo e grandi volumi | ⚪ |
| H16 | Protezione da formule nei testi esportati | ⚪ |

### Struttura obbligatoria

Un unico file Excel contenente sei fogli:

1. Monografie
2. Testate
3. Fascicoli
4. Articoli
5. Utenti
6. Prestiti

Conservare i riferimenti gerarchici e bibliografici necessari
per comprendere i collegamenti tra le registrazioni.

I fogli devono essere generati anche quando non contengono dati.

Le intestazioni devono essere in italiano.
Le date devono essere correttamente formattate.
Gli inventari devono conservare il loro formato originale.

### Anomalia bloccante v0.4.5

KeyError alla riga 972 di app_v045.py.

Istruzione interessata:

frame[col]=pd.to_datetime(frame[col],errors='coerce')

Verificare l'esistenza delle colonne prima della conversione,
la struttura dei DataFrame vuoti e le eventuali rinominazioni
delle intestazioni.

La causa specifica deve essere confermata esaminando il codice.

## I. ANTEPRIMA E IMPORTAZIONE INVENTARI

| ID | Requisito | Stato |
|---|---|---|
| I01 | Caricamento dei registri Excel | 🟢 |
| I02 | Lettura di tutti i fogli pertinenti | 🟢 |
| I03 | Segnalazione dei fogli non riconosciuti | 🟢 |
| I04 | Rilevamento delle collocazioni ripetute | 🟢 |
| I05 | Rilevamento dei possibili duplicati | 🟢 |
| I06 | Distinzione duplicati e collocazioni condivise | 🟢 |
| I07 | Confronto delle registrazioni sospette | 🟢 |
| I08 | Conferma delle anomalie legittime | 🔵 |
| I09 | Correzione manuale delle registrazioni | 🟠 |
| I10 | Rinvio delle anomalie da approfondire | 🔵 |
| I11 | Esclusione esplicita delle registrazioni duplicate | ⚪ |
| I12 | Correzione di tutti i campi bibliografici | 🟠 |
| I13 | Ricalcolo delle anomalie dopo le correzioni | 🟠 |
| I14 | Riepilogo delle verifiche | 🟢 |
| I15 | Esportazione del report di collaudo | 🟢 |
| I16 | Salvataggio delle decisioni in JSON | 🟢 |
| I17 | Ripristino delle decisioni da JSON | 🟢 |
| I18 | Ripristino integrale dei valori corretti | 🟠 |
| I19 | Conservazione del file Excel originale | 🟢 |
| I20 | Confronto preventivo con il database Supabase | ⚪ |
| I21 | Importazione definitiva dei dati Excel | ⚪ |
| I22 | Migrazione dei dati provenienti da Access | ⚪ |
| I23 | Valutazione delle modalità di acquisizione dati SBN | ⚪ |
| I24 | Report finale delle registrazioni importate e scartate | ⚪ |

| I25 | Importazione su campione, transazioni, rapporto errori e ripristino | ⚪ |

### Regole di importazione

- Leggere tutti i fogli pertinenti del registro; escludere gli scarichi previa identificazione esplicita.
- Non ignorare silenziosamente fogli o registrazioni.
- Segnalare le intestazioni non riconosciute.
- Conservare il riferimento al foglio e alla riga originale.
- Distinguere numero di registro e inventario SBN.
- Non presumere equivalenze tra prefissi inventariali.
- Distinguere duplicati da collocazioni condivise legittime.
- Consentire la conferma, la correzione e il rinvio.
- Consentire l'esclusione esplicita dei duplicati.
- Conservare il file Excel originale.
- Salvare le decisioni e tutte le correzioni effettuate.
- Ripristinare integralmente il lavoro precedente.
- Verificare le registrazioni rispetto al database esistente.
- Non importare registrazioni con anomalie irrisolte.
- Richiedere conferma esplicita prima della scrittura definitiva.

### Collaudo del 2 dicembre 2026

Registro LETTERA A:

- 168 registrazioni senza anomalie locali.
- Segnalazione dei fogli con intestazioni da verificare.
- Nessuna collocazione ripetuta rilevata nei fogli letti.
- Esportazione del report funzionante.

Registro LETTERA D utilizzato nel collaudo:

- Lettura dei quattro fogli pertinenti.
- Rilevamento delle collocazioni ripetute.
- Visualizzazione delle registrazioni sospette.
- Modifica di prova del titolo della registrazione D-24-1.
- Messaggio di conferma del salvataggio della correzione.
- Salvataggio e ripristino del file JSON.

Riepilogo visualizzato durante il test:

- Senza anomalie locali: 1559
- Da verificare per altra anomalia: 113
- Da verificare: 36
- Da ricontrollare: 2
- Totale: 1710

Questi risultati si riferiscono al file effettivamente utilizzato
nel collaudo e non necessariamente alle precedenti copie del registro.

### Anomalia rilevata

Dopo il ripristino da JSON, il titolo modificato non risulta
aggiornato correttamente.

Verificare:

- Effettivo salvataggio dei valori corretti nel JSON.
- Ripristino dei valori nella sessione.
- Aggiornamento delle tabelle di anteprima.
- Aggiornamento del report Excel.
- Ricalcolo delle anomalie.
- Coerenza tra dati visualizzati e dati salvati.

L'importazione definitiva rimane disabilitata.

## L. PANORAMICA E INFORMAZIONI

| ID | Requisito | Stato |
|---|---|---|
| L01 | Pagina iniziale riepilogativa | 🟢 |
| L02 | Contatori aggiornati delle risorse | 🔵 |
| L03 | Riepilogo prestiti e scadenze | 🟠 |
| L04 | Miglioramento grafico della panoramica | 🟠 |
| L05 | Informazioni sulla versione | 🟢 |
| L06 | Indicazione delle funzionalità mancanti | 🟢 |
| L07 | Avvertenze relative all'ambiente di collaudo | 🟢 |

La panoramica deve essere chiara, sintetica e utile
all'operatività quotidiana della biblioteca.

Le informazioni sulla versione devono essere coerenti
con le funzionalità effettivamente disponibili.

## 4. REGISTRO DELLE ANOMALIE PRIORITARIE

| ID anomalia | Descrizione | Riferimenti | Stato |
|---|---|---|---|
| AN001 | NameError nella sezione Prestiti | E15 E17 | Aperta |
| AN002 | Dismissione consentita con prestito attivo | C20 | Aperta |
| AN003 | KeyError durante esportazione Excel | H01 H10 H11 | Aperta |
| AN004 | Titolo corretto non ripristinato dal JSON | I09 I18 | Aperta |
| AN005 | Chiusura dei popup dopo le operazioni | B12 B13 | Aperta |
| AN006 | Risultati delle ricerche non adeguatamente tabellari | B05 | Aperta |
| AN007 | Etichette e campi in inglese | B01 | Aperta |
| AN008 | Visualizzazione degli ID tecnici | B09 | Aperta |
| AN009 | Date non formattate in italiano | B11 | Aperta |
| AN010 | Schede troppo estese e poco compatte | B07 | Aperta |
| AN011 | Selettori circolari al posto dei pulsanti | B08 | Aperta |
| AN012 | Lentezza durante le operazioni | B14 | Aperta |
| AN013 | Mancato suggerimento del codice testata | D03 | Aperta |
| AN014 | Categorie utenti non conformi | F04 | Aperta |
| AN015 | Assenza elenco generale utenti | F09 | Aperta |
| AN016 | Perdita selezione etichette dopo nuova ricerca | G06 | Aperta |
| AN017 | Formato grafico etichette non conforme | G08 G09 G10 G11 G13 | Aperta |
| AN018 | Dicitura della versione non uniforme | B17 | Aperta |
| AN019 | Valori None o NaN visibili | B10 | Aperta |
| AN020 | Ricerca prestiti non sufficientemente indipendente | E16 | Aperta |
| AN021 | Navigazione gerarchica periodici da migliorare | D11 D12 | Aperta |

## 5. PROGRAMMA DELLA VERSIONE 0.4.6

### Priorità 1 - Stabilità funzionale

- Ripristino della sezione Prestiti.
- Protezione delle risorse con prestiti attivi.
- Ripristino dell'esportazione Excel.
- Correzione del salvataggio e ripristino inventariale.
- Verifica della coerenza tra database e interfaccia.

### Priorità 2 - Revisione grafica complessiva

- Miglioramento generale dell'interfaccia.
- Tabelle leggibili e uniformi.
- Schede compatte.
- Pulsanti operativi.
- Eliminazione dei campi tecnici.
- Traduzione integrale delle intestazioni.
- Formattazione italiana delle date.
- Permanenza dei popup dopo le operazioni.
- Conservazione dei criteri di ricerca.
- Miglioramento della velocità di risposta.

### Priorità 3 - Completamento funzionale

- Suggerimento automatico codice testata.
- Miglioramento navigazione periodici.
- Correzione categorie utenti.
- Elenco generale degli utenti.
- Miglioramento delle ricerche.
- Completamento delle operazioni dalle schede.
- Selezione cumulativa delle etichette.
- Adeguamento ai modelli grafici originali.
- Miglioramento della gestione delle anomalie inventariali.

### Priorità 4 - Collaudo di regressione

Verificare tutte le funzionalità già implementate.

Nessuna funzionalità precedentemente funzionante deve essere
rimossa o compromessa dalle modifiche successive.

Il programma della versione 0.4.6 costituisce un obiettivo
di sviluppo, non una dichiarazione di avvenuta implementazione.

## 6. SVILUPPI SUCCESSIVI

- Importazione definitiva dei registri.
- Migrazione dei dati Access.
- Valutazione dell'integrazione con SBN.
- Completamento delle tavole Dewey.
- Promemoria automatici via email.
- Registro delle operazioni.
- Backup e ripristino.
- Collaudo contemporaneo dei tre operatori.
- Validazione complessiva della sicurezza.
- Autorizzazione alla messa in esercizio.

## 7. REGOLE DI SVILUPPO E COLLAUDO

1. Consultare questo registro prima di ogni modifica.
2. Non perdere requisiti già concordati.
3. Non introdurre modifiche funzionali non autorizzate.
4. Conservare le versioni precedenti del codice.
5. Documentare le modifiche apportate.
6. Distinguere implementazione e collaudo.
7. Non dichiarare superato un test non eseguito.
8. Eseguire controlli preliminari sul codice.
9. Eseguire test di regressione.
10. Aggiornare il registro dopo ogni sessione di collaudo.
11. Non chiudere un'anomalia prima della verifica della correzione.
12. Utilizzare dati fittizi fino alla validazione dell'ambiente.
13. Evitare la proliferazione di versioni per singole anomalie,
    salvo necessità tecniche concordate.
14. Conservare i codici identificativi dei requisiti.
15. Documentare le eventuali modifiche alla struttura del database.
16. Verificare la compatibilità delle modifiche con i dati esistenti.

## 8. CRITERI DI ACCETTAZIONE DELLE VERSIONI

Una nuova versione può essere considerata collaudata soltanto
quando:

- Le funzionalità previste sono state effettivamente verificate.
- Gli errori bloccanti interessati sono stati risolti.
- Le funzionalità precedenti continuano a funzionare.
- I dati risultano coerenti tra tutte le sezioni.
- Le operazioni non provocano perdite di dati.
- Le anomalie residue sono identificate e documentate.
- Il registro di sviluppo è aggiornato.

Il collaudo funzionale non equivale alla validazione della
sicurezza o all'autorizzazione all'utilizzo operativo.

## 9. STORICO DEL REGISTRO

### Revisione 1.0 - 2 dicembre 2026

Prima formalizzazione cumulativa dei requisiti e delle anomalie.

Versione di riferimento: 0.4.5.

Conclusa la sessione generale di ricognizione funzionale.

Prossima attività:
verifica del codice della versione 0.4.5 rispetto al registro
e progettazione coordinata della versione 0.4.6.

### Revisione 1.1 - 2 dicembre 2026

Consolidamento dei due registri, mantenendo i codici esistenti e aggiungendo quelli mancanti. Gli stati correnti prevalgono sugli stati storici; non sono stati eseguiti nuovi test né modificato il codice. I conteggi della Lettera D si riferiscono a copie differenti o non ancora riconciliate: non assumere equivalenza. Verificare anche i vincoli di unicità rispetto alle collocazioni condivise legittime, senza modifiche automatiche ai dati.

Per la 0.4.6, includere nella verifica del codice anche i requisiti reintegrati; distinguere correzioni prioritarie da sviluppi successivi, senza anticipare importazione definitiva o messa in esercizio. Gli stati verdi riferiti a singoli test non attestano il funzionamento di tutte le varianti o la sicurezza.

### Dati storici da preservare e riconfermare

- Lettera D: precedente lavoro su 1.709 record dopo rimozione di 4 duplicati; 153 segnalazioni e 1.556 senza avvisi locali. Riesaminare D-080, D-293, D-747, D-739, D-787-25, D-1231, D-1544. Il test del 2 dicembre riguarda 1.710 schede: riconciliazione ancora aperta.
- Export precedente: sei fogli e 17 registrazioni (2 monografie, 2 testate, 2 fascicoli, 2 articoli, 3 utenti, 6 prestiti), esito riferito positivo prima della regressione 0.4.5.
- Verificare prestito simultaneo dell'ultima copia, modifica copie/disponibilità durante prestito, integrità storico e non prestabilità a livello database.
- Storico sintetico: 0.2.2 deploy, menu, unicità e account; 0.3.0 ricerca e richieste schede, Dewey e utenti; 0.4.0–0.4.1 schede, fascicoli, prestiti, etichette; 0.4.2–0.4.3 anteprima inventari e decisioni; 0.4.4 prestiti fascicoli e collaudo ordinario; 0.4.5 ricognizione funzionale e anomalie aperte.

## Appendice storica — Registro del 30 novembre 2026

Testo storico conservato per tracciabilità. Gli stati e il perimetro 0.4.5 qui riportati non sostituiscono quelli correnti.

# Biblioteca ISMA — Registro cumulativo di sviluppo
Aggiornamento: 30 novembre 2026 | Versione di riferimento: 0.4.4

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

## 11. Priorità proposta per 0.4.5
1. Ripristinare ricerca indipendente e diciture contestuali.
2. Prestito/rinnovo/restituzione dalle schede con informazioni sul prestito attivo.
3. Riprodurre e risolvere anomalia rinnovo monografia.
4. Correggere export e diciture versione.
5. Eseguire regressione di tutte le funzionalità interessate e aggiornare il registro.
Le altre funzionalità restano nel backlog; nessuna viene cancellata. Priorità da confermare con l'utente. Sicurezza e backup restano condizioni necessarie prima dei dati reali.

## 12. Storico sintetico
- 0.2.2: deploy, menu, controlli unicità, account operatori.
- 0.3.0: ricerca e richieste apertura schede, Dewey e utenti.
- 0.4.0–0.4.1: modifica schede, fascicoli, prestiti, etichette; richieste albero e promemoria.
- 0.4.2–0.4.3: anteprima inventari e gestione decisioni.
- 0.4.4: prestiti fascicoli e collaudo ordinario, export; anomalie sopra riportate.

FINE DEL REGISTRO


## Revisione 1.2 — 4 dicembre 2026 — Passaggio 151

Consegna della candidata al collaudo 0.4.6. Sorgente separato dalla 0.4.5; nessuna modifica a GitHub, Streamlit o Supabase. Non sono state eseguite migrazioni né inseriti dati reali. I requisiti e gli esiti storici restano integralmente conservati. La tabella seguente integra, non annulla, gli stati precedenti: nessuna anomalia è chiusa prima del collaudo effettivo.

| Anomalia | Stato della candidata 0.4.6 | Verifica da effettuare |
|---|---|---|
| AN001 | Correzione implementata | Aprire Prestiti e provare entrambe le tipologie |
| AN002 | Blocco applicativo con lock transazionale | Dismissione con prestito attivo; restituzione e conservazione storico; concorrenza |
| AN003 | Alias SQL quotati e date Excel | Sei fogli con e senza dati; date, inventari e riferimenti |
| AN004 | Ripristino JSON, revisione widget e valori corretti | Ripetere D-24-1, esportare, ricaricare e confrontare |
| AN005 | Riapertura scheda su rerun e refresh pagina | Modifica, prestito, rinnovo, restituzione e chiusura |
| AN006 | Tabelle selezionabili con pulsante Apri | Ricerca e selezione corretta in tutti i cataloghi |
| AN007 | Traduzione campi principali; parziale | Controllare ogni schermata, inclusi campi residui |
| AN008 | ID interni rimossi dalle principali viste | Verificare tutte le schede e storico; ID conservati in export |
| AN009 | Formattazione date principali | Verificare date in schede, prestiti ed Excel |
| AN010 | Schede a due colonne e CSS; parziale | Verificare compattezza di tutte le maschere |
| AN011 | Pulsanti operativi scheda | Provare tutte le azioni |
| AN012 | Aperta: prestazioni non misurate | Tempi di risposta, grandi volumi, concorrenza |
| AN013 | Proposta progressivo testata | Inserimento, unicità, concorrenza |
| AN014 | Sei categorie esatte, nessuna riclassificazione automatica | Creazione, modifica, export, categorie storiche |
| AN015 | Elenco paginato utenti senza ricerca | Pagine, ricerca, aggiornamento |
| AN016 | Liste cumulative separate per tipo etichetta | Ricerca multipla, aggiunta, rimozione, svuotamento |
| AN017 | Tre modelli verticali con griglia e intestazione; misure provvisorie | Stampa 100%, confronto con originale e calibrazione |
| AN018 | Versione aggiornata; retrocompatibilità JSON 0.4.3 | Verificare titoli, nomi file, informazioni |
| AN019 | Normalizzazione nelle viste principali; parziale | Verificare campi nulli in tutte le viste |
| AN020 | Ricerca utenti e risorse indipendente | Ricercare separatamente, registrare prestito |
| AN021 | Navigazione collegata tramite schede e ricerca trasversale | Testata-fascicolo-articolo e ritorno, espansioni |

### Ulteriori interventi e limiti
- Ricerca avanzata monografie, collocazioni maiuscole, protezione copie e disponibilità durante prestito, esportazione selettiva e protezione da formule.
- Inventario: esclusione esplicita di duplicati nell’anteprima, segnalazione registri di scarico e righe senza titolo, correzione dei campi bibliografici nelle collisioni, ripristino JSON compatibile. Rimangono da ampliare correzione delle anomalie non associate a collisioni, ricalcolo completo di tutte le anomalie e confronto con Supabase. Importazione definitiva disabilitata.
- Etichette: proporzioni ricostruite dal modello Excel, non equivalenza tipografica certificata. Formati stretti 13×5, larghi 8×4, intermedi 10×2; misure modificabili e font PDF sostitutivi. Necessaria prova fisica.
- Restano aperti i requisiti non verificati: monografie solo consultazione (schema da confermare), Dewey completa, vincoli e progressivi concorrenti, sicurezza, backup/ripristino, audit, importazione Access/Excel/SBN, promemoria, prestazioni e autorizzazione all’uso reale. Non si dichiara completato l’intero perimetro originario.

### Verifiche locali realmente eseguite
- Compilazione Python: superata.
- Sette test locali: compilazione, date/valori/ID, generazione PDF multipagina per tre modelli, validazione correzioni, lettura registro sintetico e collisioni, alias export e conversione date su tabella vuota, durate e blocco prestiti con connessione simulata. Tutti superati.
- Non disponibili Streamlit e psycopg nell’ambiente locale: nessun test di integrazione UI/PostgreSQL, nessuna verifica SQL su database reale, nessun collaudo fisico delle etichette. I test locali non certificano la sicurezza.

### Passaggio successivo
152: caricare app_v046.py in isma_app/ senza sovrascrivere app_v045.py; sostituire il registro con questa revisione, conservando la cronologia Git. 153: app Streamlit separata, stesso ambiente demo e configurazione Secrets esistente, senza pubblicare credenziali. 154: collaudo con soli dati fittizi, iniziando dalle quattro anomalie bloccanti. 155: registrare esiti e aggiornare gli stati esclusivamente sulla base delle prove.
