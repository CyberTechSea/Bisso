# BISSO

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24691748.svg)](https://doi.org/10.5281/zenodo.24691748)

**Verifica visiva e verificabile della coerenza di fascicoli, offerte di gara e manoscritti.**

> *English summary.* BISSO checks the internal and cross-document consistency of administrative files, tenders and
> scientific manuscripts. Findings proposed by an analyst, a language model or deterministic detectors are accepted
> only if every quoted passage exists in the source and every claimed absence is confirmed. Critical violations are
> never averaged into a global score. The visual interface replays a recorded event trace and can re-run the
> verification with other matching algorithms and thresholds. Design choices are validated with a mutation benchmark.

![Regia: banco di lettura, rilievi, Rielabora, tracciabilità e percorso di revisione](docs/img/regia.png)

## Perché

Un assistente che «trova incoerenze» può inventare citazioni. BISSO separa chi propone da chi verifica: il modello
(o l'analista, o un rilevatore) propone; un verificatore scritto in codice accetta solo ciò che ha prove nel testo.
La grafica mostra soltanto eventi registrati, e ogni segno porta al brano originale.

## Cosa fa

- **Motore di confronto generico** (rilevatore `confronti`): da ogni documento, in italiano o in inglese, estrae
  le affermazioni confrontabili (importi, percentuali, quantità con unità, durate, date, conteggi, versioni,
  parametri, anche scritti nel codice come `np.timedelta64(10, "m")`) con la loro voce, e le allinea tra
  documenti senza frasi preimpostate. Segnala la stessa voce con valori incompatibili (tenendo conto
  dell'arrotondamento) e il valore riferito a più soggetti che coincide con quello di uno solo. Non confronta
  voci con soggetti, atti, partizioni (lotto, stazione, WP) o anni diversi. Dichiara la **verificabilità per
  confronto**: quanti valori del principale hanno un riscontro altrove, e quindi quanti il confronto non può
  né confermare né smentire.
- **Verifica delle citazioni** con quattro livelli di rigore: identico, normalizzato, tollerante (allineamento di
  Sellers), parafrasi (Jaccard su 5-grammi). Nei livelli tolleranti **numeri e negazioni devono coincidere**.
- **Tassonomia di nove tipi di incoerenza** con vincoli critici non compensabili e **percorso di revisione**.
- **Ruoli dei documenti**: documento principale, allegati, versioni precedenti, riferimenti (norme, piani,
  capitolati) e contorno (corrispondenza, osservazioni di terzi). I vincoli critici si contano sul principale;
  i difetti degli altri documenti restano nel report come «critici nel fascicolo»; le osservazioni di terzi
  vengono messe alla prova dei documenti (confermate o smentite, con le prove).
- **Controlli su fonti esterne** (escono solo identificativi, mai il testo; risposte in cache con data):
  - **norme UE** su Cellar, il registro ufficiale dell'Ufficio delle pubblicazioni (SPARQL): atto inesistente,
    non più in vigore, e per un numero sbagliato l'atto della stessa data con titolo compatibile;
  - **norme italiane** su Normattiva: comma o lettera citati, soglie d'importo (es. affidamento diretto), atti
    abrogati richiamati dopo l'abrogazione;
  - **nomi scientifici** su WoRMS con confronto approssimato (TAXAMATCH): refusi, sinonimi, famiglie;
  - **bibliografia** su Crossref: DOI inesistenti, anno o primo autore diversi, ritrattazioni.
- **Digitale, cyber e IA, per RTD, CISO / referente per la cybersicurezza e referente IA** (rilevatori `norme` e
  `digitale`, `bisso ruoli`):
  - norme NIS2 (d.lgs. 138/2024), l. 90/2024, perimetro, ACN, CAD, accessibilità (l. 4/2004, d.lgs. 106/2018,
    d.lgs. 82/2022) e IA (l. 132/2025, AI Act);
  - d.lgs. 65/2018 citato dopo l'abrogazione, e estremi con il tipo d'atto sbagliato («D.L. 138/2024», «D.Lgs.
    90/2024»);
  - determinazioni ACN e AgID già sostituite alla data del documento (specifiche di base NIS 164179/2025 →
    379907/2025; la bozza delle Linee guida IA → determinazione 169/2026);
  - edizioni superate del Piano triennale per l'informatica nella PA;
  - scadenze di accessibilità (23 settembre, 31 marzo) e termini di notifica degli incidenti (24 ore, 72 ore, un
    mese, 15 giorni) diversi da quelli di legge;
  - modelli `nis2-misure-base`, `ia-strategia-pa` e `accessibilita-dichiarazione` per confrontare piani e
    dichiarazioni.

  Ogni voce del catalogo porta la sua fonte. Sui 47 PIAO degli enti di ricerca: sei estremi con il tipo d'atto
  sbagliato, tutti reali.
- **Rilevatori deterministici interni**: rinvii a tabelle, figure o allegati inesistenti, campi di Word rotti e
  indice non aggiornato; p-value incompatibili (logica statcheck) e GRIM; **massimi impossibili** per media,
  deviazione standard e n (disuguaglianza di Samuelson); **numerosità implicita** delle medie complessive
  (estensione di GRIM ai dati aggregati); coordinate (punti anomali, UTM ricalcolato, superfici, stesso vertice
  diverso tra documenti); termini scaduti prima della firma e date di firma dichiarate diverse dalle firme
  digitali; CUP e CIG malformati o diversi; citazioni autore-anno senza voce in bibliografia e viceversa.
- **Controprova sui documenti originali**: impronte ricalcolate e seconda lettura indipendente di ogni file;
  ogni prova è marcata robusta o fragile.
- **Codice sorgente** tra i documenti (Python, R, Jupyter, MATLAB, JavaScript, Java, C/C++, Go, Rust, SQL,
  shell, configurazioni): il rilevatore «codice» confronta parametri, versioni e funzioni dichiarati nel testo
  con quello che il codice fa davvero.
- **Conti delle tabelle** rifatti: quantità × prezzo, subtotali, totali, righe di scenario.
- **Regia sonora** facoltativa: mattoni e scie sintetizzati che seguono blocchi e collegamenti.
- **Errata corrige** verificate: il testo nuovo deve esserci, il vecchio non più.
- **Registro delle modifiche** frase per frase tra versioni, nella traccia e nel report.
- **OCR** automatico delle pagine scansionate (tesseract), segnalato nel report.
- **Tracciabilità dei requisiti**: matrice requisiti × documenti con stato coperto, non trovato o contraddetto.
- **Somme ricalcolate** dai valori citati.
- **Regia** con *Riproduci* e *Rielabora* (livello, soglia, ancore), curva di sensibilità e istogramma dei punteggi.
- **Report statico** stampabile e **risultati.json** con impronte sha256 dei documenti.
- **Morfometria dello scheletro** (`bisso scheletro`): le sezioni di un disciplinare sono riconosciute come punti
  omologhi del bando tipo ANAC che gli si adatta meglio (n. 1/2017 o n. 1/2021), allineate con l'analisi di
  Procrustes generalizzata (senza rotazione: gli assi hanno un significato) e descritte da componenti principali,
  griglie thin-plate spline ed energia di flessione. Segnala salti e doppioni nella numerazione delle sezioni
  (che spostano tutti i rinvii «art. N»), numerazione implicita persa nel PDF, inversioni d'ordine, sezioni
  omesse e sezioni proprie; ricostruisce la **filogenesi delle copie** dalle frasi rare condivise (UPGMA,
  Newick). Pagina `morfospazio.html` con albero e scheletri affiancati, PCA, TPS e tabella delle anomalie.
- **Confronto con lo schema** (`bisso schema schema.json`): un documento solo contro il modello da cui dovrebbe
  derivare (le prestazioni di un contratto, le analisi di un piano, i contenuti minimi di una norma). Per ogni
  elemento dice se è trattato in un titolo, solo nel testo o per niente, cita la fonte dell'obbligo, allinea Metodi
  e Risultati e confronta le sezioni con la versione precedente.
- **Console dinamica** nell'interfaccia: ogni evento dell'analisi (lettura, citazione cercata e ritrovata,
  rilievo, fonte esterna, controprova, passi della morfometria) arriva in diretta via Server-Sent Events, con
  contatori, fasi, istogramma dell'attività e filtri.
- **Banco di prova a mutazioni** per misurare falsi allarmi e mancati rilevamenti; `bisso banco caso.json
  --confronti` altera valori a caso nel principale e conta quanti ne ritrova il motore di confronto.

## Dimostrazioni

Nel repository ci sono due casi inventati, pronti da provare: `esempi/gara-fittizia` (con report e regia già
calcolati in `esiti/`) ed `esempi/manoscritto-fittizio`. I banchi sui casi pubblici (gare CNR, MS-DOS, ReactOS,
Parcels, 62 disciplinari CNR 2019–2023) sono descritti in `docs/banchi.md` e `docs/banco_esempi.md`; i documenti
originali non sono inclusi e si scaricano dalle fonti indicate. I casi non pubblici di chi usa BISSO vanno tenuti
in `casi_privati/`, che è escluso dal repository.

## Installazione

```bash
pip install .            # dal repository
pip install ".[modello]" # per far proporre i rilievi a un modello via API
```

Python 3.10 o successivo. Per i PDF usa `pdftotext` se presente, altrimenti `pypdf`.

## Uso

### Interfaccia

```bash
bisso                # apre http://127.0.0.1:8765 (solo su questa macchina): pagina d'avvio
```

Si indica una cartella o un documento; BISSO propone se trattarlo come **fascicolo** (un documento principale con
allegati e fonti, verificato affermazione per affermazione) o come **corpus** (molti documenti dello stesso tipo,
analizzati nel laboratorio). I due modi condividono la libreria dei modelli e si passano il lavoro: un fascicolo si
colloca in un corpus, una foglia del cladogramma si apre come fascicolo. `bisso gui` e `bisso lab` aprono
direttamente l'uno o l'altro.

Durante l'analisi la **console dinamica** mostra in diretta cosa fa il motore. Un riquadro a parte lancia la
morfometria dello scheletro su una cartella di disciplinari e apre il morfospazio.

**Come leggere la console.**

- *Barre*: ognuna conta gli eventi del motore in un quarto di secondo; le 60 barre coprono gli ultimi 15 secondi,
  la più a destra è adesso. L'altezza è relativa al picco visibile, i colori seguono la legenda sotto il grafico
  (lettura, citazione trovata, citazione non trovata, rilievo, esito, fonte esterna, controprova, struttura). Una
  colonna alta e rossa vuol dire molte citazioni non ritrovate in poco tempo; una lunga fila viola, attesa delle
  fonti in rete.
- *Audio* (spento per impostazione, pulsante accanto alla legenda): una nota breve per evento, con altezza diversa
  per tipo; tono basso e duro per un rilievo critico o una citazione non trovata; un bordone di fondo sale di
  volume e di altezza con le ultime barre. Serve a seguire l'analisi senza guardare lo schermo.
- *Righe `controprova_doc`*: «file identico a quello analizzato» conferma che il file sul disco è lo stesso letto
  all'inizio (impronta SHA-256). «Seconda lettura» dice con quale estrattore è stato riletto. Senza `pdftotext`
  (su macOS: `brew install poppler`) la rilettura usa pdfminer, se installato, altrimenti pypdf in modalità layout:
  in quel caso la controprova è parziale, perché la stessa libreria ha già fatto la prima lettura.

Si sceglie il **documento principale**, gli **allegati** e il **materiale di contorno**; nella tabella del
fascicolo si corregge il ruolo di ogni file (per esempio «versione precedente di…» o «riferimento»), si scelgono
rigore, controlli e fonti esterne (in rete o solo dalla cache), si aggiungono eventuali requisiti da tracciare.
I file vengono copiati in `casi_privati/` (esclusa da git) e da lì partono report e regia.

### Laboratorio: scheletro, copie e modelli

```bash
bisso lab            # l'applicazione, aperta sul corpus
```

Per corpus di documenti che derivano da uno stesso modello (disciplinari sul bando tipo ANAC, PIAO sullo schema
del DM 132/2022, atti e progetti su un formato comune): morfometria dello scheletro con landmark, cladogramma con
massima parsimonia e massima verosimiglianza e bootstrap, median-joining network, linkage disequilibrium e
**confronto fra testi** con i brani in comune che passano da una sezione all'altra. La vista **Modelli** contiene
la libreria dei modelli e l'editor per crearne di nuovi, partendo da uno schema ufficiale, dal corpus o a mano, e
provandoli sul corpus prima dell'analisi. Tutto in locale. La guida completa è in
[docs/laboratorio.md](docs/laboratorio.md) e nel link *Guida* dell'interfaccia.

![Laboratorio: confronto fra testi](docs/img/lab_confronto.png)

### Sentinella: cosa esce dalle fonti pubbliche e cosa ti riguarda

`bisso sentinella` (oppure **Sentinella** nella pagina d'avvio) scorre le fonti pubbliche elencate in
`src/bisso/dati/sentinella.json`:

| Sorgente | Cosa legge | Indirizzo |
|---|---|---|
| ANAC · pubblicità legale | avvisi di gara (API `avvisi-full-text`), con i link ai documenti | pubblicitalegale.anticorruzione.it |
| Gazzetta Ufficiale · serie generale, 2ª serie (UE), 5ª serie (contratti) | sommario RSS dell'ultima Gazzetta | gazzettaufficiale.it/rss/SG, S2, S5 |
| CSIRT Italia (ACN) | allerte e bollettini (RSS) | acn.gov.it/portale/feedrss/… (da confermare al primo avvio) |
| CERT-AgID | campagne di phishing e malware (RSS) | cert-agid.gov.it/feed/ (da verificare) |

Ogni voce trovata passa per tre filtri, tutti dichiarati:

- **temi**: espressioni regolari per contratti pubblici, NIS e cybersicurezza, vulnerabilità, IA, PA digitale,
  accessibilità, protezione dei dati, università e ricerca;
- **catalogo di BISSO**: la voce cita un atto che BISSO usa nei controlli (`norme_it.json`, `atti_digitale.json`,
  `requisiti_anac.json`). Se lo modifica, corregge o proroga, finisce in cima: il catalogo potrebbe essere
  invecchiato, ed è BISSO stesso a dirlo;
- **inventario**: un file di testo con prodotti e fornitori che usi (un nome per riga, `#` per i commenti). Le
  allerte che li nominano «ti riguardano».

Per gli avvisi ANAC con un link diretto a un PDF, la sentinella scarica il disciplinare e ci passa il rilevatore
`requisiti` (regole R1–R6). Molti link portano al portale della stazione appaltante: quei documenti restano «da
prendere a mano», e così quelli dietro un captcha.

**Cortesia verso i siti.** Pausa minima fra due richieste allo stesso sito (2–3 s), tetto di richieste per
scansione, `robots.txt` rispettato, stop immediato del sito a una risposta 429/503 o a una pagina con captcha (i
captcha non si aggirano). Le risposte vanno in cache: i feed valgono un'ora, i documenti per sempre. Lo
User-Agent dichiara BISSO; con `--contatto` aggiunge la tua email per chi gestisce i siti. Escono solo richieste
di lettura: nessun documento tuo lascia il computer.

**La dashboard.** Ogni elemento corrisponde a eventi reali:

- *schede delle sorgenti*: stato, voci, nuove (mai viste nelle scansioni precedenti), pertinenti, richieste e
  cache, con l'attività degli ultimi 20 secondi;
- *cortesia per sito*: richieste sul tetto, attesa passata a rispettare la pausa, motivo dello stop;
- *fascio delle voci*: sorgente → emittente → tema → riscontro (atto del catalogo, prodotto dell'inventario,
  regola R1–R6). Ogni filo è una voce (fino a 12 per collegamento, poi conta lo spessore), il colore è il tema;
  un clic su un nodo filtra l'elenco «da guardare»;
- *da guardare*: prima l'inventario, poi le modifiche al catalogo, le clausole R1–R6, le voci nuove pertinenti;
- *calendario*, *imbuto* (dalle voci trovate a quelle da guardare), *temi*, *requisiti R1–R6*, *registro* e la
  barra dell'*attività* con legenda e audio facoltativo.

**Osservatorio** (solo dal vivo, sopra le schede delle sorgenti):

- *nastro delle notizie*: CSIRT Italia, CERT-AgID e il catalogo CISA delle vulnerabilità sfruttate (KEV) degli
  ultimi 14 giorni; in rosa le voci che nominano il tuo inventario, in rosso quelle legate a ransomware. Passandoci
  sopra si ferma;
- *globo*: la sede (configurabile in `sentinella.json`), gli archi verso gli enti interrogati (la sede dell'ente,
  non il server) con un impulso a ogni richiesta, e la costellazione Starlink. Gli elementi orbitali vengono da
  CelesTrak, scaricati al più una volta ogni 2 ore come chiede CelesTrak; la posizione è calcolata nel browser con
  un modello kepleriano e la deriva J2 (errore di decine di km, non è SGP4). Una spazzata radar gira ogni 6 secondi;
  il pulsante **radar** aggiunge un fruscio appena udibile e un'eco a ogni giro;
- *Internet in Italia* (Cloudflare Radar): traffico delle ultime 48 ore a intervalli di 15 minuti, confrontato con
  lo stesso orario del giorno prima, e paesi d'origine degli attacchi web (layer 7) verso zone fatturate in Italia
  nelle ultime 24 ore, in percentuale; gli stessi attacchi diventano archi rossi sul globo. Serve un token API di
  Cloudflare con lettura Radar, salvato in `~/.bisso/cloudflare_token` (permessi 600) o in `CLOUDFLARE_API_TOKEN`:
  non finisce mai nei report né nella pagina. Cache di 15 minuti. Il contatore del traffico di questo computer resta
  disponibile in `/sentinella/oss/rete` per agganciare in seguito gli apparati (SNMP o NetFlow, o un NAS);
- *polso dei siti istituzionali*: tempo di risposta di ACN, AgID, ANAC, Gazzetta Ufficiale, CERT-AgID, GARR e SZN,
  con una richiesta HEAD al minuto per sito e solo mentre la pagina è aperta. Il traffico dei siti PA non è
  pubblicato da nessuno: si misura quanto rispondono adesso.

Il catalogo CISA KEV è anche una sorgente della scansione (`cisa_kev`): le CVE aggiunte nel periodo che nominano un
prodotto dell'inventario finiscono in cima a «da guardare».

**Testi dell'interfaccia.** Titoli, sottotitoli, note e pulsanti della dashboard stanno in
`src/bisso/dati/sentinella_testi.json`. Per cambiarli senza toccare il codice: `bisso sentinella --testi` crea
`~/.bisso/sentinella_testi.json`; si modificano i valori (non le chiavi) e si ricarica la pagina, senza riavviare
BISSO. Le chiavi tolte tornano al testo predefinito; l'HTML non viene interpretato.

**Suono.** Il pulsante sotto il globo passa fra tre modi: *radar* (fruscio appena udibile ed eco a ogni giro della
spazzata), *calcolatore* (raffiche di bip brevi in stile elaboratore anni '70, più fitte quando la sentinella
lavora) e *spento*. I suoni sono sintetizzati nel browser, nessun file audio.

**Polso, colori.** Verde: il sito risponde. Arancione: risponde, ma il certificato è configurato male (catena
incompleta, nome sbagliato, scaduto: il motivo è scritto accanto). Rosso: errore o nessuna risposta.

A fine scansione la cartella `sentinella_esiti/<data-ora>/` contiene `esito.json`, `traccia.jsonl` e
`report.html`: la stessa dashboard, che rigioca la scansione e si apre senza BISSO.

```bash
bisso sentinella                                         # dashboard dal vivo
bisso sentinella --scansiona --giorni 7 --inventario ~/inventario.txt --contatto tu@ente.it
bisso sentinella --scansiona --sorgenti gu_sg csirt      # solo alcune sorgenti
bisso sentinella --scansiona --parole disciplinare "igiene urbana" --max-disciplinari 20
bisso sentinella --scansiona --offline                   # rigira l'ultima raccolta dalla cache
```

Limiti: le clausole R1–R6 sono prassi diffusa (13 disciplinari su 17 ne contengono almeno una), quindi la
sentinella produce un elenco di controlli, non indizi di bandi su misura. I filtri per tema sono espressioni
regolari: segnalano anche voci che parlano di un tema senza cambiarlo. La forma della risposta dell'API ANAC non è
documentata: la lettura è tollerante, e se cambia la scheda della sorgente dice «risposta non JSON» o 0 voci.

### Riga di comando

```bash
bisso analizza esempi/gara-fittizia --out risultati
bisso analizza esempi/manoscritto-fittizio --out risultati-ms --offline
bisso analizza esempi/gara-fittizia --livello tollerante --soglia 0.9
bisso banco esempi/gara-fittizia --out banco
bisso doi 10.1021/am300292v --email nome@ente.it
bisso scheletro disciplinari/ --out scheletro --banco 10   # morfometria + banco di mutazioni strutturali
bisso schema casi_privati/caso/schema_relazione.json      # un documento contro il suo schema
bisso vetrina dimostrazioni --out index.html               # casi, morfospazi e confronti in una pagina
bisso modelli                                             # libreria dei modelli (distribuiti e tuoi)
bisso lab --corpus ~/piao --modello piao-2022 --bootstrap 200 --out esiti/piao   # laboratorio senza interfaccia
```

Ogni analisi produce `report.html`, `regia.html`, `risultati.json` e `traccia.jsonl`.

### Proposte da un modello

```bash
export ANTHROPIC_API_KEY=...
bisso analizza mio-caso --proponi --consenti-invio
```

Il testo dei documenti viene inviato all'API: l'opzione `--consenti-invio` è obbligatoria. Le proposte vengono
salvate e si possono rielaborare senza richiamare il modello (`--proposte file.json`). Per documenti riservati o
manoscritti in revisione si lavora senza modello (rilevatori e analista) o con un modello locale.

## Descrivere un caso

Una cartella con i documenti e un `caso.json`:

```json
{
 "titolo": "Gara fittizia",
 "modalita": "multiplo",
 "documenti": {"CAP": {"titolo": "Capitolato", "file": "capitolato.md"},
               "ALFA": {"titolo": "Offerta Alfa", "file": "offerta_alfa.md"}},
 "rilevatori": ["rinvii", "importi"],
 "requisiti": [{"id": "R2", "titolo": "Ripristino entro 4 ore", "documenti": ["ALFA"],
                "cerca": ["ripristino dei dati avviene entro 4 ore dalla segnalazione"]}],
 "conti": [],
 "rilievi": [{"id": "A1", "tipo": "contraddizione", "gravita": "alta", "titolo": "...", "spiegazione": "...",
              "citazioni": [{"doc": "ALFA", "testo": "entro 4 ore"}], "assenze": [{"doc": "ALFA", "termine": "penale"}]}]
}
```

Formati supportati: PDF (con OCR per le pagine scansionate), DOCX, Markdown, testo. Tipi di rilievo:
`numerica`, `contraddizione`, `statistica`, `citazionale`, `copertura`, `rinvio`, `clausola`, `implicita`,
`terminologica`, `osservazione` (osservazioni di terzi messe alla prova). I casi sono dati, mai codice.

Campi facoltativi di `caso.json`:

- in ogni documento `ruolo` (`principale`, `allegato`, `versione_precedente`, `riferimento`, `contorno`),
  `versione_di` per le versioni precedenti, `data`;
- `errata`: correzioni dichiarate `{id, titolo, doc, vecchio, nuovo}`;
- `medie`: medie complessive da ricontrollare contro i sottogruppi `{id, gruppo, titolo, n_dichiarati,
  complessiva: {doc, testo, valore}, parti: [...]}`;
- `parametri.ambito`: limita un rilevatore ad alcuni ruoli (es. le citazioni bibliografiche solo sul principale);
- `fonti`: `cache` (anche condivisa, es. `../cache_fonti`), `offline`, `email`.

Quando la macchina di analisi non raggiunge le fonti, le risposte raccolte altrove si registrano in cache con
`Fonti.registra_voce(fonte, identificativo, dati, url, data, provenienza)`: l'analisi resta ripetibile e ogni
prova dichiara data e provenienza.

**I documenti reali non vanno mai nel repository**: usa `casi_privati/`, esclusa da git.

## Esempi

Le cartelle in `esempi/` contengono documenti **inventati**: una gara con due offerte e un manoscritto. La cache
delle fonti del manoscritto è sintetica (DOI con prefisso di prova 10.5555) e permette la demo senza rete.

## Documentazione

- [Laboratorio](docs/laboratorio.md): guida all'interfaccia, scelta e creazione dei modelli, lettura dei pannelli
- [Metodo](docs/metodo.md): principio, tassonomia, livelli, ancore, banco di prova
- [Stato dell'arte e posizionamento](docs/stato_arte.md)
- [Protocollo di valutazione](docs/valutazione.md)
- [Risultati del banco sugli esempi](docs/banco_esempi.md)

## Test

```bash
pip install ".[test]" && python -m pytest
```

Il test di parità controlla che le formule di confronto della regia (JavaScript) diano gli stessi esiti del motore
Python.

## Limiti

La verifica garantisce che le prove esistono, non che l'interpretazione sia corretta. «Non trovato» non vuol dire
«assente». Il confronto tra documenti trova solo i valori ripetuti in più documenti: un valore che compare una
volta sola non si può smentire così, e il report lo dice. I test statistici sono domande per gli autori, non accuse. Non è un parere legale.

## Citare

Vedi [CITATION.cff](CITATION.cff). Ogni versione pubblicata su GitHub viene archiviata su Zenodo con un DOI.

## Licenza

[EUPL-1.2](LICENSE).

## How to cite

> Patti, F. P. (2026). *BISSO: verifiable visual consistency checking of administrative files, tenders and manuscripts* (Version 0.15.1) [Computer software]. Zenodo.
> https://doi.org/10.5281/zenodo.24691748

The DOI above always resolves to the latest version; each release also has its own DOI on Zenodo
(0.15.1: https://doi.org/10.5281/zenodo.24691749). Citation metadata are in `CITATION.cff` (GitHub: *Cite this
repository*).
