# Registro delle modifiche

## 0.15.1 — 2026-11-30
- Windows: i collegamenti della vetrina usano «/» anche su Windows (prima `gare\x\esiti\regia.html`); lettura e
  scrittura dei file e dell'uscita di pdftotext, tesseract e node sempre in UTF-8, indipendente dalla codifica di
  sistema (cp1252 su Windows).
- CI: le combinazioni sistema × Python continuano anche se una fallisce; azioni aggiornate (Node.js 24).

## 0.15.0 — 2026-11-29
- Sentinella: lettura corretta dell'API ANAC reale (campi annidati in templates → sections; data ISO; tipologia
  dell'avviso nel titolo). «Da guardare» mostra anche le voci pertinenti già viste.
- Nuova sorgente CISA KEV (vulnerabilità sfruttate), confrontata con l'inventario.
- Osservatorio dal vivo: nastro delle notizie (CSIRT Italia, CERT-AgID, CISA KEV), globo con sede, enti interrogati
  e costellazione Starlink da CelesTrak (cache di 2 ore, propagazione kepleriana con J2), spazzata radar con audio
  facoltativo, traffico di questo computer, polso dei siti istituzionali (HEAD al minuto, solo a pagina aperta).
  Contorni delle terre: Natural Earth 1:110m (pubblico dominio).
- Pannello «Internet in Italia» da Cloudflare Radar (token dell'utente, cache 15 minuti) al posto del traffico del
  computer; archi degli attacchi web verso l'Italia sul globo. Satelliti: con CelesTrak in 403 si usano gli ultimi
  elementi in cache e si riprova ogni 20 minuti. Audio del radar più udibile.
- Testi dell'interfaccia della sentinella in `dati/sentinella_testi.json`, modificabili dall'utente in
  `~/.bisso/sentinella_testi.json` (`bisso sentinella --testi`). Suono a tre modi: radar, calcolatore, spento.
  Polso: il motivo degli errori di certificato è scritto in chiaro e colorato in arancione.

## 0.14.0 — 2026-11-29
- Sentinella (`bisso sentinella`, voce **Sentinella** nella pagina d'avvio): scorre ANAC pubblicità legale,
  Gazzetta Ufficiale (serie generale, 2ª e 5ª serie), CSIRT Italia e CERT-AgID. Filtri dichiarati: temi, atti del
  catalogo di BISSO citati o modificati (il catalogo segnala da sé quando può essere invecchiato), inventario di
  prodotti e fornitori dell'utente. I disciplinari raggiungibili come PDF passano al rilevatore `requisiti`.
- Cortesia verso i siti: pausa minima per host, tetto di richieste, robots.txt, stop su 429/503 e captcha, cache
  datata; voci «nuove» rispetto alle scansioni precedenti.
- Dashboard dal vivo e in replay: schede delle sorgenti, cortesia per sito, fascio sorgente → emittente → tema →
  riscontro (un filo per voce), elenco «da guardare», calendario, imbuto, temi, regole R1–R6, registro, attività con
  legenda e audio. Il report salvato è la stessa pagina e rigioca la scansione.

## 0.13.1 — 2026-11-28
- Controprova senza `pdftotext`: la seconda lettura dei PDF passa a pdfminer, se installato, o a pypdf in modalità
  layout (marcata «controprova parziale»). Prima il programma mancante compariva come «errore: FileNotFoundError»
  e sembrava un documento non trovato; ora gli errori dicono cosa manca e come installarlo.
- Console dinamica: barre colorate per tipo di evento con legenda; sonificazione facoltativa (Web Audio, spenta
  per impostazione) con una nota per evento e un bordone che segue l'attività; righe `controprova_doc` riscritte
  in chiaro («file identico a quello analizzato · seconda lettura: …»).

## 0.13.0 — 2026-11-28
- Nuovo rilevatore `requisiti`: confronta le clausole della sezione «requisiti di ordine speciale» dei disciplinari
  con l'art. 100 del d.lgs. 36/2023 (testo dal 31/12/2024) e con le posizioni ANAC (delibere 284/2025, 408/2025,
  parere 345/2025, parere 593/2024). Regole: servizi analoghi su meno di dieci anni (R1); fatturato globale fuori dai
  migliori tre degli ultimi cinque anni (R2); fatturato specifico su un triennio (R3); certificazioni come requisito
  (R4); beni o sedi già in gara (R5); vincoli territoriali (R6). Per i bandi anteriori al correttivo le finestre
  triennali diventano una nota «testo previgente». Rilievi «da verificare»: ANAC e TAR leggono diversamente la
  tassatività. Catalogo in `dati/requisiti_anac.json`.
- Validazione su 20 disciplinari di igiene urbana: Catanzaro aprile 2025 (delibera 284/2025) → i 4 rilievi ANAC
  ritrovati; Catanzaro agosto 2025 (corretto) → nessuno; Sabaudia (delibera 408/2025) → finestra triennale e
  certificazioni ritrovate, non il fatturato specifico chiesto al posto del globale; 44 clausole segnalate, tutte
  del tipo dichiarato a una revisione manuale. 13 dei 17 disciplinari successivi al correttivo contengono almeno
  una clausola che ANAC ha censurato altrove.
- Risultato negativo documentato: dN/dS e clausole «orfane» non riconoscono i bandi su misura in una prova cieca
  (le clausole più censurate sono prassi diffusa).
- Data del documento: prima la marca temporale della firma, poi la data di testata ripetuta, poi la più recente
  non di scadenza (un cronoprogramma spostava la data di un rapporto NIS2 e generava un falso rilievo).
- Correzioni: `ripartizioni` non conta più le percentuali tra parentesi come parti «di cui»; `identificativi` non
  legge parole («CIG DATI») come CIG; il modello ANAC 2021 riconosce i titoli del bando tipo n. 1/2023.

## 0.12.0 — 2026-11-28
- Digitale, cyber e IA per RTD, CISO / referente per la cybersicurezza e referente IA.
- Catalogo norme (`dati/norme_it.json`):
  - nuove voci, ciascuna con il ruolo a cui interessa: d.lgs. 138/2024, d.lgs. 65/2018 (abrogato dal 16/10/2024),
    l. 90/2024, d.l. 105/2019, d.l. 82/2021, CAD, d.l. 179/2012, l. 4/2004, d.lgs. 106/2018, d.lgs. 82/2022,
    l. 132/2025;
  - nuova sezione `_confusioni`: gli estremi con il tipo d'atto sbagliato diventano un rilievo «da verificare»;
  - un atto abrogato citato senza date nella frase si confronta con la data del documento, salvo richiami storici
    («in vigenza del», «previgente», anni anteriori all'abrogazione).
- Nuovo rilevatore `digitale` sul catalogo `dati/atti_digitale.json`, aggiornato al 28/11/2026, con fonti e ruoli:
  - determinazioni ACN (specifiche di base, Portale e servizi NIS) e AgID (Linee guida IA, accessibilità) superate
    alla data del documento, e bozze citate come norma;
  - edizione e aggiornamento del Piano triennale per l'informatica nella PA;
  - scadenze di accessibilità;
  - termini di notifica degli incidenti (separati da quelli GDPR) e degli interventi risolutivi;
  - avviso nel registro quando il catalogo ha più di sei mesi.
- La data del documento non conta le scadenze («entro il…») e le date future.
- Nuovi modelli nella categoria *Digitale, cyber e IA*: `nis2-misure-base`, `ia-strategia-pa`,
  `accessibilita-dichiarazione`. I titoli in minuscolo dei moduli compilati online si riconoscono.
- `bisso ruoli [--ruolo rtd|ciso|ia]` elenca norme, determinazioni, atti UE, programmi, termini e modelli per ruolo.
- Sui 47 PIAO degli enti di ricerca: sei estremi con il tipo d'atto sbagliato, tutti reali (D.L. 138/2024, D.Lgs.
  90/2024, D.L. 82/2005, D.Lgs. 179/2012). Il corpus è servito anche a tarare le regole.
- Test: 104.

## 0.11.0 — 2026-11-28
- Selezione sulle clausole (`selezione`, `bisso selezione`, pannello e sezione del report): il rapporto dN/dS
  applicato ai documenti. Classi: non sinonime (soglie, termini, negazioni, modali, vincoli, con classi di
  equivalenza «deve/dovrà»), sinonime, rinvii e neutre (anni, date, codici, numerazione). Siti conservati: contesti
  di parole che l'80% dei documenti completa con lo stesso valore; i parametri del modello non contano. Test di
  Poisson contro il tasso della famiglia senza il documento, corretto per quanto il documento riscrive la sezione;
  Benjamini–Hochberg. Banco di mutazioni dirette ai siti conservati.
- Sui 62 disciplinari CNR: 24 sezioni su 27 con ω < 1 (copiate fedelmente), ω > 1 in premesse, criterio,
  offerta economica; nessuna sezione significativa dopo la correzione; al primo posto della lista una stipula a 35
  giorni contro i 60 di 31 gare. Banco (200 prove): cinque obblighi cambiati → prima sezione del documento
  nell'84%, primo 1% del corpus nel 92%, significativa nel 56%; un obbligo → 52% nel primo 1%; nessuna
  segnalazione per le parole cambiate. Sui PIAO di enti diversi non ci sono siti conservati.

## 0.10.0 — 2026-11-28
- Un'applicazione sola (`bisso`, oppure `bisso app`): un server per fascicoli e corpus, con una pagina d'avvio che
  riconosce cosa c'è nel percorso indicato (un documento, un caso già descritto, un corpus riconosciuto da un modello
  della libreria o con titoli simili, un fascicolo con allegati di tipo diverso) e propone il modo e il modello.
  `bisso gui` e `bisso lab` aprono la stessa applicazione sul fascicolo o sul corpus.
- Dal fascicolo al corpus: «Collocalo in un corpus» e il campo *Documento da collocare*. Il documento entra
  nell'analisi segnato, e il pannello «Il documento nella sua popolazione» riporta distanza di Procrustes e
  percentile, sezioni mancanti e inversioni, parenti nell'albero con il sostegno MP/ML, gruppo, e per i cinque
  documenti più vicini blocchi condivisi, testo in comune, in sede o spostato e il brano più lungo; anche nel report.
- Dal corpus al fascicolo: un clic su una foglia del cladogramma apre il documento come fascicolo, senza copiarlo.
- Fascicolo da un percorso: una cartella senza `caso.json` o un singolo file diventano un caso (principale scelto dal
  nome o dalla dimensione, gli altri allegati).
- Un solo formato per modelli e schemi: sezioni (per il corpus) ed elementi con obbligo e fonte (per il fascicolo),
  ciascuno ricavato dall'altro se manca. `bisso schema` accetta un modello della libreria; `bisso modelli --importa`
  porta uno schema di fascicolo nella libreria senza i percorsi del caso; l'editor apre un JSON per intero; nel
  fascicolo, «Confronta con un modello».
- Errore chiaro quando un corpus non ha caratteri informativi (prima il bootstrap si fermava con un errore numerico).
- La morfometria del laboratorio usa la stessa soglia di sezioni della matrice (5 per i modelli «a forma»).

## 0.9.0 — 2026-11-28
- Laboratorio (`bisso lab`): interfaccia con inserimento, modalità di analisi e uscita dinamica (Server-Sent
  Events), report statico. Matrice dei caratteri (blocchi di testo copiati, presenza e ordine delle sezioni,
  difetti), massima parsimonia (Fitch, NJ, addizione casuale, NNI, CI e RI) e massima verosimiglianza (Mk + Mkv,
  Lewis 2001) scritte da zero e verificate contro l'enumerazione esaustiva; bootstrap in parallelo con i sostegni
  MP/ML su ogni nodo, gruppi con ML ≥ 70, barra di scala; NEXUS e Newick.
- Median-joining network con vettori mediani (Bandelt, Forster e Röhl 1999), linkage disequilibrium fra i blocchi
  (r², D', test dei quattro gameti, decadimento con la distanza), codici uniformi delle foglie con colori per
  categoria e tabella.
- PIAO: schema del DM 30 giugno 2022, n. 132 come modello; titoli riconosciuti dalla forma (sezioni e
  sottosezioni senza numerazione comune, sommari e voci di elenco scartati). Corpus di 47 PIAO 2024–2028 di 18
  enti di ricerca: 46 analizzati; con 200 repliche, per 15 dei 17 enti con almeno due edizioni le edizioni formano
  un clade con sostegno ≥ 97 in MP e in ML (eccezioni: CNR, sostegno 3/3, e AREA, a scala vicino alla radice).
- Libreria dei modelli in JSON (`bisso/modelli/`, più quelli dell'utente in `~/.bisso/modelli/`): categorie
  (atti, gare, progetti, istruttorie, programmazione), famiglie di modelli che competono documento per documento,
  modalità di riconoscimento dei titoli. `bisso modelli` per elencarli; `--modello` accetta qualunque id o famiglia.
- Editor dei modelli nell'interfaccia: sezioni proposte da uno schema ufficiale (PDF, DOCX, TXT) o emerse dal
  corpus, modifica a mano, prova immediata sul corpus (copertura per sezione, matrice documenti × sezioni,
  inversioni, titoli frequenti senza sezione da aggiungere), salvataggio.
- Confronto fra testi (`sintenia_testi`): i documenti più legati come colonne, i tratti identici di almeno 8 parole
  come nastri animati, classificati in sede, spostati in un'altra sezione o fuori modello; scelta libera fino a sei
  documenti; anche nel report.
- Ambito *PA ed enti di ricerca* attivo, *Progetti scientifici* predisposto.
- Guida del laboratorio (`docs/laboratorio.md`, anche nell'interfaccia al link *Guida*).
- PDF letti con `pypdf` quando `pdftotext` manca.

## 0.8.0 — 2026-11-28
- Morfometria dello scheletro (`bisso scheletro`, moduli `scheletro` e `morfospazio`): titoli di sezione del corpo
  (non dell'indice), omologia con i bandi tipo ANAC n. 1/2017 e n. 1/2021 scelti documento per documento,
  coordinate (centro, log-estensione pesata), GPA senza rotazione con stima iterativa dei punti mancanti, distanza
  di Procrustes, PCA, allometria, TPS ed energia di flessione, forme anomale oltre mediana + 3·MAD.
- Anomalie di struttura: salto di numerazione, numero ripetuto, numerazione implicita (persa nel PDF), inversione
  d'ordine, sezione senza omologo. Titoli con accento combinante, virgolette, spaziatura giustificata; righe di
  tabella e celle che vanno a capo esclusi.
- Filogenesi delle copie: 8-grammi rari (in 2 documenti e al più in un terzo), distanza 1 − Jaccard, UPGMA,
  Newick, coppie più vicine.
- Banco di mutazioni strutturali: salto, doppione, scambio di sezioni, sezione tolta con rinumerazione.
- Corpus di 62 disciplinari CNR 2019–2023 (elenco con URL e impronte SHA-256): 49 allineati (40 sul modello 2017,
  9 sul 2021), 5 difetti di numerazione tutti confermati a mano, ricordo per mutazione > 99%.
- Console dinamica nella GUI: eventi della traccia in diretta (Server-Sent Events, `/flusso`), contatori, fasi,
  istogramma dell'attività, filtri; riquadro per lanciare la morfometria da una cartella.
- Traccia: ascoltatori in tempo reale (`trace.ascolta`), silenziati dentro `trace.sospeso()`.
- Vetrina: sezione «Struttura dei documenti» con i morfospazi trovati nelle cartelle.
- Modello emerso dal corpus: allineamento multiplo a stella dei titoli (Needleman–Wunsch sulle parole), senza
  modello esterno. Sui 49 disciplinari allineati ritrova 25 delle 26 sezioni ANAC 2017 (29 su 30 del 2021 nel
  sottoinsieme telematico) e la sezione propria del CNR «Regole di condotta per l'utilizzazione del sistema».
- `bisso schema`: confronto di un singolo documento con lo schema da cui dovrebbe derivare (contratto, piano,
  norma o buona pratica, dichiarata come tale). Titoli a più livelli con salti e doppioni, esito per ogni elemento
  (in un titolo, solo nel testo con citazione e pagina, assente), citazione della fonte ritrovata alla lettera,
  corrispondenza Metodi ↔ Risultati, sintenia con la versione precedente. Pagina `schema.html`; in vetrina la
  sezione «Confronto con lo schema».

## 0.7.0 — 2026-11-28
- Vetrina (`bisso vetrina`): una pagina con tutti i casi analizzati, divisi in gare, codice e progetti, con i
  numeri di ciascuno e i collegamenti a regia e report; dalla regia una freccia riporta alla vetrina.
- Pacchetto di dimostrazioni con 16 casi pubblici, esiti già calcolati, licenze dei sorgenti e lo script
  `genera_dimostrazioni.sh` che rigenera tutto sul Mac e aggiunge i casi riservati in una vetrina separata.
- Codice C: costanti `#define` (decimali ed esadecimali); campi di bit (`UCHAR x:2`) non sono assegnazioni.
- Famiglie di costanti divergenti tra gli stessi due file riunite in un solo rilievo.
- File di testo senza estensione (README, HACKING, INSTALL…).
- Elenchi lunghi di file citati e non caricati riassunti in un rilievo.
- Banco ReactOS (intestazioni SDK, 751 file): attributi GPT a 32 bit in ntdddisk.h contro 64 bit in winioctl.h,
  API_VERSION_NUMBER 9 contro 7 tra dbghelp.h e imagehlp.h, HEAP_TAG_SHIFT 18 contro 16 tra mmtypes.h e winnt_old.h.

## 0.6.1 — 2026-11-28
- Banco di 10 gare CNR tenute da parte (sorteggio con seme registrato, codice congelato con impronta): alla
  cieca 54 rilievi, 14 veri (9 difetti), 11 allegati non caricati, 29 falsi; un arresto su un importo scritto
  «€ 7,000,00». Dopo le correzioni: 24 rilievi, 10 veri, 11 allegati, 3 falsi.
- Lettura dei numeri: «7,000,00» e «7.000.00» letti come 7000,00; numeri illeggibili esclusi dai confronti invece
  di fermare l'analisi.
- Rinvii: didascalie «Tabella N» da sole su una riga; allegati non caricati segnalati come informazione (bassa,
  da verificare); indice sfasato riunito in un solo rilievo; numeri di paragrafo doppi nell'indice; titoli solo se
  allineati a sinistra e non frasi o righe di tabella.
- Importi: solo tra documenti diversi e fuori dalle righe di tabella.
- Motore di confronto: numeri di paragrafo, codici fiscali e telefoni esclusi; scomposizioni tra parentesi
  escluse; parte di un elenco contro il totale non è una discordanza.
- Codice: assembly (.ASM, .INC), BASIC, Pascal, Fortran, COBOL; costanti EQU in esadecimale; file in codifica DOS
  (cp437) e Windows; confronto tra file solo nella stessa cartella o tramite INCLUDE; AH contro AX (35h e 3521h)
  non è una discordanza; assegnazioni nei commenti ignorate; conteggi nei commenti ignorati.
- Testo contro codice: solo identificatori riconoscibili (con _ , cifre o maiuscole interne) o parametri noti;
  commenti assembly (;) esclusi.
- Nomi e identificativi: non si applicano ai file di codice.
- Banco sul codice MS-DOS 2.0 e 4.0: vedi docs/banchi.md.

## 0.6.0 — 2026-11-27
- Motore di confronto generico (`affermazioni.py`, rilevatore `confronti`): estrazione di importi, percentuali,
  quantità con unità (convertite), durate, date, conteggi, versioni e parametri con la loro voce, in italiano e
  in inglese (lingua stimata per documento, concetti bilingui), e nel codice (identificatori, timedelta).
  Allineamento per somiglianza pesata delle voci; esclusione di soggetti, atti, partizioni e anni diversi;
  compatibilità con l'arrotondamento; aggregati uguali a una sola componente. Allineamenti deboli solo come
  riscontri concordi, mai come allarmi.
- Verificabilità per confronto nel report e in risultati.json.
- Banco C a mutazioni per il motore di confronto (`bisso banco --confronti`).
- Rinvii: le figure di Markdown e LaTeX contano come definite; chiavi [@chiave] e \\cite{} assenti dal .bib.
- Codice: niente falsi allarmi su nomi di pacchetti (Drifters.jl) e su file dentro indirizzi web.
- CITATION.cff tra i formati letti.
- Nuovo rilevatore «ripartizioni»: quote dello stesso totale (importo, budget, punteggio) oltre il 100%, parti «di
  cui» che superano il totale.
- Rinvii: articolo «del presente contratto/capitolato» assente da tutto il fascicolo; «del presente codice» (o
  decreto, legge, regolamento) dentro un capitolato o un contratto, segno di testo copiato da una norma.
- Ripartizioni: tabelle dei criteri di valutazione (somma dei punti massimi dei criteri contro il massimo
  dichiarato nel testo che le introduce), lette sul testo a colonne dei PDF.
- Ripartizioni: percentuali applicate male («2% del prezzo base … € 2.812,11» con una base di 72.459,02 €) e
  costi «compresi nell'offerta» superiori all'offerta (schema delle offerte MePA).
- Nuovo rilevatore «nomi»: nomi propri con le stesse lettere in ordine diverso (Marimar/Mariamr); le varianti per
  una lettera restano fuori perché nei collaudi erano quasi sempre parole diverse.
- Confronti: le offerte di concorrenti diversi (campo «gruppo») non si confrontano tra loro.
- Rinvii: titoli dei documenti letti senza badare a maiuscole («allegato C»).
- Collaudo alla cieca su una gara CNR scelta a caso (CIG 8350076CB0): 2 rilievi veri (campo di Word rotto, CUI
  etichettato come CUP), nessun falso allarme; mancata la garanzia provvisoria sbagliata, trovata dopo l'aggiunta
  del controllo sulle percentuali applicate.
- Collaudo su una gara reale non pubblica (14 documenti con le offerte): alla cieca 1 falso allarme e
  nessun problema vero; dopo i controlli aggiunti 2 rilievi veri.
- Collaudo su una gara pubblica CNR-IIT (CIG 8858269AD2, disciplinare e capitolato originali): alla cieca 0
  rilievi; con i controlli aggiunti 5 rilievi veri, tutti confermati dalla controprova sugli originali (quote di
  pagamento al 110%; criteri che valgono 75 punti contro gli 80 dichiarati, nel disciplinare e nel capitolato;
  «articolo 32 del presente codice» in un capitolato; articolo 16 inesistente). I controlli sono stati scritti
  dopo aver letto il caso: vanno confermati su fascicoli nuovi.
- Collaudo su un fascicolo pubblico mai visto (Parcels v4: articolo JOSS, script, metadati): nessun rilievo
  sull'originale, timestep e date del testo ritrovati nello script, 3 mutazioni su 3 trovate dove c'era un
  riscontro.

## 0.5.0 — 2026-11-27
- Controprova sui documenti originali: impronte sha256 ricalcolate, seconda lettura con estrattore indipendente
  (pypdf/pdftotext, python-docx, rilettura dei sorgenti), ogni citazione e assenza ricercata di nuovo; prove
  robuste o fragili nel report, nella regia e in risultati.json.
- Codice sorgente come documento (Python, R, Jupyter, MATLAB, JavaScript/TypeScript, Java, C/C++, Go, Rust,
  SQL, shell, configurazioni e requisiti): letto a blocchi di 120 righe, citabile alla lettera.
- Nuovo rilevatore «codice»: parametri dichiarati nel testo contro le assegnazioni nel codice, versioni delle
  dipendenze contro i requisiti, file e funzioni citati ma assenti.
- Nuovo rilevatore «aritmetica»: quantità × prezzo, subtotali, totali di colonna, righe di scenario.
- Regia: suono sintetizzato (mattone quando nascono blocchi e prove, scia quando si tracciano i collegamenti,
  tonfo per le prove mancanti, due note basse per i vincoli critici), spento per impostazione, con volume.
- Importi più severi (niente confronti tra colonne della stessa riga); didascalie in maiuscolo riconosciute;
  interfaccia con un solo documento principale e senza doppio avvio.

## 0.4.0 — 2026-11-27
- Interfaccia locale `bisso gui`: documento principale, allegati, materiale di contorno, ruoli modificabili,
  rigore, controlli, fonti esterne in rete o solo cache, requisiti.
- Ruoli dei documenti e criticità relativa al documento principale; nuovo tipo `osservazione` per le
  osservazioni di terzi messe alla prova dei documenti.
- Prove esterne datate nei rilievi (`ProvaEsterna`) e registro di tutte le consultazioni nel report e nella regia.
- Connettori a richiesta unica con cache per voce: Cellar SPARQL (EUR-Lex), Normattiva, WoRMS TAXAMATCH, Crossref.
- Nuovi rilevatori: norme, specie, coordinate, termini, samuelson, citazioni, identificativi, versioni; campi
  di Word rotti e indice non aggiornato nei rinvii.
- Errata corrige verificate e medie complessive con numerosità implicita.
- Lettura dei DOCX molto grandi (lxml huge_tree) e OCR delle pagine scansionate.
- Primo collaudo su un fascicolo reale (non pubblico): 13 documenti, 45 rilievi, 111 controlli esterni.

## 0.3.0 — 2026-11-27
- Pacchetto installabile (`pip install .`) con comando `bisso` (analizza, banco, regia, doi).
- Casi descritti in JSON: nessun codice eseguibile nei casi.
- Tassonomia di nove tipi di incoerenza con vincoli critici non compensabili e percorso di revisione.
- Ancore: nei confronti tolleranti numeri e negazioni citati devono coincidere (motivate dal banco di prova).
- Rilevatori deterministici: rinvii pendenti, statistiche (p-value, GRIM), importi, bibliografia (Crossref e Retraction Watch).
- Matrice di tracciabilità requisiti × documenti e matrice dei collegamenti tra documenti.
- Banco di prova a mutazioni per verificatore e rilevatori.
- Regia con Riproduci e Rielabora (livello, soglia, ancore) e report statico stampabile.
- Esempi pubblici fittizi: gara d'appalto e manoscritto.

## 0.2.0 — 2026-11-27
- Prototipo su un fascicolo reale (non pubblico): livelli di rigore, traccia eventi, prima regia.
