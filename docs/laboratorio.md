# BISSO: guida all'interfaccia

BISSO lavora in due modi, dalla stessa applicazione:

- **Fascicolo**: un documento principale con i suoi allegati, le versioni precedenti e le fonti (una gara con il
  disciplinare e i capitolati, una relazione con il contratto e il piano). Verifica le affermazioni confrontandole
  fra documenti e con le fonti, e lo confronta con il suo modello.
- **Corpus**: molti documenti che dovrebbero derivare da uno stesso modello. È il *laboratorio* descritto nella
  maggior parte di questa guida.

I due modi usano la stessa libreria di modelli e si passano il lavoro (vedi [Dal fascicolo al corpus e
ritorno](#dal-fascicolo-al-corpus-e-ritorno)).

Il laboratorio confronta molti documenti che dovrebbero derivare da uno stesso modello: disciplinari di gara
costruiti sul bando tipo ANAC, PIAO costruiti sullo schema del DM 132/2022, determine, relazioni istruttorie o
progetti scritti su un formato comune. Risponde a tre domande:

1. **Quanto ogni documento si discosta dal modello**: quali sezioni mancano, quali sono fuori ordine, quanto
   pesa ogni parte (morfometria dello scheletro, con le sezioni del modello usate come punti omologhi).
2. **Chi ha copiato da chi**: quali documenti condividono brani di testo identici non presenti nel modello, e
   come si raggruppano (cladogramma con massima parsimonia e massima verosimiglianza, bootstrap, network).
3. **Dove passano i brani copiati**: da quale sezione di un documento a quale sezione di un altro (confronto fra
   testi).

Tutto il calcolo avviene sul tuo computer. Nessun testo viene inviato in rete.

![Il laboratorio durante un'analisi di 47 PIAO](img/lab_analisi.png)

## Indice

- [Avvio](#avvio)
- [La pagina di avvio: fascicolo o corpus](#la-pagina-di-avvio-fascicolo-o-corpus)
- [Dal fascicolo al corpus e ritorno](#dal-fascicolo-al-corpus-e-ritorno)
- [Digitale, cyber e IA: RTD, CISO e referente IA](#digitale-cyber-e-ia-rtd-ciso-e-referente-ia)
- [La pagina in breve](#la-pagina-in-breve)
- [1. Dove e come caricare i documenti](#1-dove-e-come-caricare-i-documenti)
- [2. Come scegliere il modello](#2-come-scegliere-il-modello)
- [3. Come creare un nuovo modello](#3-come-creare-un-nuovo-modello)
- [4. Le opzioni dell'analisi](#4-le-opzioni-dell-analisi)
- [5. Come leggere i pannelli](#5-come-leggere-i-pannelli)
- [6. Esiti e file](#6-esiti-e-file)
- [7. Riga di comando](#7-riga-di-comando)
- [8. Limiti e cautele](#8-limiti-e-cautele)
- [9. Problemi frequenti](#9-problemi-frequenti)

## Avvio

```bash
pip install .              # dalla cartella del repository, una volta (e a ogni aggiornamento)
bisso                      # apre http://127.0.0.1:8765: la pagina d'avvio
bisso gui                  # la stessa applicazione, aperta sul fascicolo
bisso lab                  # la stessa applicazione, aperta sul corpus
```

Opzioni utili: `--porta 8790` se la 8765 è occupata; `--out cartella` per decidere dove finiscono gli esiti dei
corpus (per impostazione `lab_esiti/` nella cartella da cui lanci il comando); `--cartella` per la cartella di
lavoro dei fascicoli (per impostazione `casi_privati/`, esclusa da git); `--non-aprire` per non aprire il browser.
Il server ascolta solo su questa macchina (127.0.0.1): non è raggiungibile da altri computer della rete.

Per leggere i PDF serve `pdftotext` (pacchetto *poppler*): sul Mac `brew install poppler`, su Debian/Ubuntu
`apt install poppler-utils`. Senza, BISSO usa `pypdf`, che però impagina peggio e a volte spezza i titoli.

## La pagina di avvio: fascicolo o corpus

![La pagina di avvio: BISSO riconosce un corpus di PIAO e propone il modello](img/app_avvio.png)

Scrivi il percorso di una cartella o di un documento (o premi **Sfoglia**) e premi **Riconosci**. BISSO guarda
cosa contiene e propone un modo, evidenziando una delle due schede:

| Cosa trova | Proposta |
|---|---|
| un solo documento | fascicolo |
| una cartella con `caso.json` | fascicolo già descritto (ruoli, requisiti, rilievi impostati) |
| meno di 4 documenti | fascicolo: troppo pochi per un corpus |
| 4 o più documenti, riconosciuti da un modello della libreria | corpus, con quel modello già selezionato |
| 4 o più documenti con titoli di sezione simili fra loro | corpus, con il modello emerso |
| 4 o più documenti con titoli diversi | fascicolo: un principale con allegati di tipo diverso |

È una proposta: si apre l'uno o l'altro modo con un clic sulla scheda. Aprendo come fascicolo una cartella senza
`caso.json`, BISSO prepara il caso senza copiare i file: sceglie come principale il documento che lo dichiara nel
nome (relazione, disciplinare, capitolato, contratto, piano, progetto…) o il più grande, gli altri diventano
allegati; i ruoli si correggono nella tabella del fascicolo. Sotto le schede, i fascicoli aperti di recente.

## Dal fascicolo al corpus e ritorno

**Dal fascicolo al corpus: «Collocalo in un corpus».** Dopo la verifica di un fascicolo, il pulsante apre il
laboratorio con il documento principale nel campo *Documento da collocare*. Scegli la cartella di un corpus dello
stesso tipo (per esempio altre relazioni finali di commessa) e avvia: il documento entra nell'analisi come
`ESAME-…`, segnato con ★ e in arancio negli scheletri e nel cladogramma, e in cima compare il pannello **Il
documento nella sua popolazione**:

![Un PIAO collocato fra quelli di altri enti](img/app_popolazione.png)

| Indicatore | Cosa dice |
|---|---|
| distanza di Procrustes | quanto la struttura si discosta dal consenso del corpus, e quanti documenti sono più vicini al consenso di lui |
| sezioni riconosciute | quante sezioni del modello porta, quali mancano, quante sono fuori ordine |
| parente più stretto | il gruppo più piccolo dell'albero che lo contiene, con il sostegno MP/ML; poi il cerchio più ampio |
| testo in comune | per i cinque documenti più vicini: quota di blocchi condivisi, quota di testo identico in ciascuno dei due, quanto è in sede o spostato, il brano comune più lungo |
| gruppo | il gruppo del cladogramma a cui appartiene, se c'è |

**Confronta** apre i due documenti nel *Confronto fra testi*. Lo stesso campo si usa anche da solo: qualunque
documento esterno al corpus si colloca così. Se il modello riconosce troppo poche sezioni del documento, il
pannello lo dice e suggerisce un altro modello.

**Dal corpus al fascicolo: clic su una foglia.** Nel cladogramma ogni foglia è un link: il documento si apre come
fascicolo, in una nuova scheda, pronto per la verifica completa (rilievi, citazioni, regia). Il corpus individua i
documenti anomali; la verifica dice perché.

**Confronta con un modello.** Nel fascicolo, dopo l'analisi, il pulsante confronta il documento principale con
un modello della libreria: per ogni elemento atteso dice se il documento lo tratta in un titolo, solo nel testo
(con la citazione) o per niente. È lo stesso confronto di `bisso schema`.

## Digitale, cyber e IA: RTD, CISO e referente IA

BISSO controlla anche gli atti di chi cura transizione digitale, cybersicurezza e intelligenza artificiale in un
ente: procedure di gestione degli incidenti, piani di adeguamento NIS2, sezioni del PIAO sulla digitalizzazione,
dichiarazioni di accessibilità, strategie e regolamenti sull'IA. `bisso ruoli` (o `bisso ruoli --ruolo ciso`)
elenca tutto quello che viene controllato per ciascun ruolo.

**Nel fascicolo**, due rilevatori, attivi per impostazione:

- **norme**: riconosce il d.lgs. 138/2024 (decreto NIS), la l. 90/2024, il d.l. 105/2019 (perimetro), il d.l.
  82/2021 (ACN), il CAD (d.lgs. 82/2005), il d.l. 179/2012, la l. 4/2004, il d.lgs. 106/2018, il d.lgs. 82/2022 e
  la l. 132/2025 sull'IA. Segnala il d.lgs. 65/2018 (prima NIS, abrogato dal 16 ottobre 2024) citato in un atto
  successivo, e gli estremi con il **tipo d'atto sbagliato**: «D.L. 138/2024», «D.Lgs. 90/2024», «D.L. 82/2005»,
  «D.Lgs. 179/2012», «D.Lgs. 82/2021». Gli atti UE (AI Act 2024/1689, NIS2 2022/2555, GDPR, direttiva 2016/2102,
  decisione 2018/1523) si controllano dal vivo sul registro Cellar, come sempre.
- **digitale**, sul catalogo `dati/atti_digitale.json`:
  - **determinazioni ACN e AgID superate** alla data del documento. Esempi: la 164179/2025 sulle specifiche di
    base NIS, sostituita dalla 379907/2025 dal 15 gennaio 2026; le determinazioni sul Portale ACN e i servizi NIS;
    la bozza delle Linee guida AgID sull'IA (determinazione 17/2025), adottate con la determinazione 169 del 9
    novembre 2026;
  - **Piano triennale per l'informatica nella PA**: edizione precedente alla 2024-2026, o aggiornamento 2025 dopo
    l'uscita dell'aggiornamento 2026. I piani ICT dell'ente («Piano triennale ICT») e i richiami storici («stato di
    attuazione del Piano 2022-2024») non si segnalano;
  - **scadenze di accessibilità**: dichiarazione entro il 23 settembre, obiettivi entro il 31 marzo;
  - **termini sugli incidenti**: pre-notifica e segnalazione entro 24 ore, notifica completa entro 72 ore,
    relazione finale entro un mese, interventi risolutivi indicati dall'ACN entro 15 giorni. I 72 ore del GDPR
    (notifica al Garante) non si confondono con quelli NIS.

La **data del documento** è la più recente scritta nel testo che non sia una scadenza («entro il…», «fino al…») e
che non cada nel futuro. Un atto del 2025 che cita una determinazione allora vigente non genera rilievi. Ogni
rilievo dice a quale ruolo interessa. Resta «da verificare» quando la voce del catalogo non viene dal sito
dell'autorità. Il catalogo porta la data di aggiornamento: dopo sei mesi il registro delle consultazioni avverte
che va rivisto, perché le determinazioni ACN cambiano spesso.

**Nella libreria**, categoria *Digitale, cyber e IA*:

| Id | Per | Sezioni |
|---|---|---|
| `nis2-misure-base` | CISO | le sei funzioni del Framework nazionale (GOVERN, IDENTIFY, PROTECT, DETECT, RESPOND, RECOVER), riconosciute anche dai codici delle categorie (GV.OC, PR.AT…); determinazione ACN 379907/2025 |
| `ia-strategia-pa` | referente IA, RTD | le tredici fasi del cap. 4 delle Linee guida AgID 169/2026 (strategia, contesto, obiettivi, norme tecniche, casi d'uso, governance, rischio, valutazione d'impatto, piano operativo, risorse, implementazione, monitoraggio, miglioramento), più classificazione AI Act, trasparenza e dati |
| `accessibilita-dichiarazione` | RTD | modello della decisione (UE) 2018/1523 ripreso da AgID: stato di conformità, contenuti non accessibili, redazione, feedback e recapiti, procedura di attuazione |

Con `nis2-misure-base` si confrontano, per esempio, i piani di adeguamento di più enti del CODIGER: quali funzioni
mancano, in che ordine sono trattate, chi ha copiato da chi. Con `bisso schema nis2-misure-base --documento
piano.pdf` si controlla un solo piano.

**Cautele.** La struttura di `ia-strategia-pa` viene da una sintesi pubblicata delle Linee guida: va riscontrata
sul testo AgID. Per `nis2-misure-base` le categorie dei due allegati (soggetti importanti ed essenziali) vanno
riscontrate sull'allegato pertinente. Sui 47 PIAO degli enti di ricerca il controllo ha trovato sei estremi con il
tipo d'atto sbagliato, tutti reali. Quel corpus è servito anche a tarare le regole (i richiami storici al Piano
2022-2024): non è una validazione indipendente.

## La pagina in breve

Nel laboratorio, in alto a sinistra, l'**ambito**: *PA ed enti di ricerca* (atti, gare, progetti, istruttorie,
programmazione). L'ambito *Progetti scientifici* è predisposto ma non ancora attivo. Accanto, i collegamenti alla
pagina d'avvio (**BISSO**) e al **Fascicolo**, e le due **viste** del corpus:

| Vista | A cosa serve |
|---|---|
| **Corpus** | scegli cartella, modello e opzioni; segui l'analisi in tempo reale; scarica report e file |
| **Modelli** | la libreria dei modelli: consultarli, provarli su un corpus, crearne di nuovi |

La barra in alto a destra mostra la fase in corso e l'avanzamento; il link **Guida** apre questa pagina.

## 1. Dove e come caricare i documenti

I documenti **non si caricano**: si indica una **cartella del tuo computer** che li contiene, dalla pagina
d'avvio oppure nella vista *Corpus*, campo **Cartella**: scrivi il percorso (per esempio `~/Downloads/piao/txt`) oppure premi **Sfoglia** e
naviga fino alla cartella; sotto l'elenco compare quanti documenti leggibili contiene.

**Formati letti**: `.pdf` (con testo, non scansioni), `.docx`, `.txt`, `.md`. Se accanto a un PDF c'è un `.txt`
con lo stesso nome, vale il `.txt`: è il modo per correggere a mano un'estrazione venuta male.

**Filtro sul nome dei file**: un'espressione regolare sul nome (senza estensione), vuoto = tutti. Serve quando
nella cartella ci sono anche allegati o documenti di altro tipo. Esempi:

| Filtro | Prende |
|---|---|
| *(vuoto)* | tutti i documenti della cartella |
| `disc\|discipl` | solo i disciplinari |
| `2025` | solo i file con 2025 nel nome |
| `^(ISS\|ENEA)_` | solo i file che cominciano con ISS_ o ENEA_ |

**Quanti documenti**: almeno 4; i risultati diventano interessanti da una ventina. Il bootstrap con 200 repliche
su 50 documenti lunghi richiede da qualche minuto a un quarto d'ora, secondo i processori.

**Come nominare i file**: il nome decide il codice delle foglie del cladogramma. La parte prima del primo `_` è
la **categoria** (l'ente, l'ufficio, il tipo di gara: un colore per categoria). Se il nome contiene un periodo
`AAAA-AAAA`, come i piani triennali, il codice è categoria e anno; altrimenti categoria e numero progressivo:

| Nome del file | Codice | Categoria | Anno |
|---|---|---|---|
| `ISS_2025-2027.pdf` | `ISS-25` | ISS | 2025 |
| `CNR_IRET_disc_2021.pdf` | `CNR01` | CNR | 2021 |
| `DIP_8141456E04_disc.pdf` | `DIP01`, `DIP02`… | DIP | — |

Conviene quindi rinominare i file come `ENTE_anno` o `CATEGORIA_codice`. La tabella *Foglie* riporta sempre il
nome completo accanto al codice.

**Cosa evitare**: PDF scansionati senza testo (vanno prima passati all'OCR); più documenti nello stesso file;
allegati mescolati al documento principale (falsano la struttura: un PIAO con gli allegati incollati ha decine di
«sezioni» in più). Un documento con troppo poche sezioni riconosciute viene **escluso** dall'analisi e
segnalato nella console (soglia: 6 sezioni per i modelli numerati, 5 per quelli riconosciuti dalla forma).

**Riservatezza**: i testi restano sul computer. Per i documenti non pubblici usa una cartella fuori dal
repository (per esempio `casi_privati/`, già esclusa da git).

## 2. Come scegliere il modello

Il **modello** è il documento da cui ti aspetti che il corpus derivi: lo schema ufficiale, il bando tipo, il
formato imposto da una norma o da un ente finanziatore. Le sue sezioni sono i **punti omologhi**: per ogni
documento si cerca la sezione corrispondente a ciascuna sezione del modello, come in morfometria si cerca lo
stesso punto anatomico su ogni esemplare.

Il menu **Modello** elenca:

| Voce | Quando usarla |
|---|---|
| una **famiglia** (es. *Bandi tipo ANAC, il più adatto fra 2 modelli*) | quando il corpus copre più versioni dello stesso schema: per ogni documento vince la versione che riconosce più sezioni con meno inversioni |
| un **modello** della libreria (es. *ANAC 1/2017*, *PIAO DM 132/2022*) | quando sai quale schema hanno seguito tutti |
| **Nessuno: modello emerso dal corpus** | quando non esiste uno schema ufficiale, o per controllare se lo schema ufficiale è davvero quello seguito |

Sotto il menu compare la descrizione del modello scelto, con il link per aprirlo nell'editor.

**Modelli disponibili oggi** (`bisso modelli` li elenca da riga di comando):

| Id | Categoria | Riconoscimento | Fonte |
|---|---|---|---|
| `anac-2017` | gare | titoli numerati | Bando tipo ANAC n. 1/2017, delibera n. 1228 del 22/11/2017 |
| `anac-2021` | gare | titoli numerati | Bando tipo ANAC n. 1/2021, delibera n. 773 del 24/11/2021 |
| `piao-2022` | programmazione | dalla forma | DM 30 giugno 2022, n. 132 (PIAO), art. 2–6 e allegato |
| `nis2-misure-base` | digitale | dalla forma | Determinazione ACN 379907/2025, Framework nazionale |
| `ia-strategia-pa` | digitale | dalla forma | Linee guida AgID per l'adozione di IA nella PA, determinazione 169/2026 |
| `accessibilita-dichiarazione` | digitale | dalla forma, anche titoli in minuscolo | Decisione di esecuzione (UE) 2018/1523; Linee guida AgID |

**Come capire se il modello è quello giusto, prima di lanciare l'analisi**: vista *Modelli* → apri il modello →
indica la cartella del corpus → **Prova sul corpus**. Il modello è adatto se:

- la maggior parte delle sezioni è riconosciuta in più del 60% dei documenti (barra verde);
- quasi tutti i documenti stanno sopra la linea tratteggiata della matrice *Documenti × sezioni*;
- le inversioni d'ordine sono poche e concentrate in pochi documenti;
- l'elenco *Titoli frequenti senza sezione* contiene solo titoli marginali (premesse, indici).

Se invece molte sezioni restano rosse, molti documenti finiscono sotto la linea o tra i titoli senza sezione ce
ne sono di ricorrenti e sostanziali, il modello non è quello seguito dal corpus: prova la famiglia, il modello
emerso, oppure creane uno (sezione 3).

**Modelli ufficiali come taxa esterni**: con la casella spuntata, il modello entra nell'analisi come un
documento in più, senza i blocchi di testo (che sono `?`), e fa da **radice** del cladogramma. È la scelta
corretta quando il modello è davvero l'antenato comune; toglila con il modello emerso o quando il corpus non
deriva tutto dallo stesso schema.

## 3. Come creare un nuovo modello

Vista **Modelli** → **Nuovo modello**.

![L'editor dei modelli con la prova sul corpus](img/lab_modelli.png)

### I campi

| Campo | Significato |
|---|---|
| **Nome** | etichetta nei grafici; il modello compare come gruppo esterno «[Nome]» |
| **Id** | nome del file (`id.json`); se vuoto si ricava dal nome |
| **Categoria** | atti, gare, progetti, istruttorie, programmazione, altro: ordina il menu |
| **Famiglia** | modelli con la stessa famiglia competono documento per documento (es. due versioni di uno schema) |
| **Riconoscimento dei titoli** | *numerati*: titoli del tipo «12. CRITERIO DI AGGIUDICAZIONE» (bandi, disciplinari, capitolati); *dalla forma*: titoli senza numerazione comune, riconosciuti perché brevi, isolati, in maiuscolo o numerati a più livelli (PIAO, piani, relazioni) |
| **Versione, Fonte, Descrizione** | da dove viene lo schema: link, delibera, decreto. Servono a chi riusa il modello |

### Da dove partire

Tre modi, combinabili:

1. **Sezioni dal documento di riferimento**: indica lo schema ufficiale (PDF, DOCX o TXT; **Sfoglia** permette di
   scegliere il file). Ogni titolo diventa una sezione, con un'espressione di partenza. Funziona al meglio con lo
   schema vero e proprio (il bando tipo, il formato del finanziatore); con un documento lungo propone decine di
   titoli, e si tengono solo sezioni e sottosezioni di primo e secondo livello.
2. **Sezioni emerse dal corpus**: allinea i titoli di tutti i documenti della cartella di prova
   (allineamento multiplo con Needleman–Wunsch) e propone le sezioni presenti in almeno metà dei documenti. È il
   modo per ricostruire uno schema che nessuno ha scritto ma che tutti seguono.
3. **A mano**: **+ sezione** e si compilano chiave, titolo ed espressione.

Le proposte **sostituiscono** le sezioni in tabella: poi si correggono a mano.

### La tabella delle sezioni

Ogni riga è un punto omologo:

- **Chiave**: identificativo breve e stabile (`oggetto`, `fabbisogni`). Compare nei grafici e nella matrice:
  cambiala il meno possibile dopo aver lanciato analisi.
- **Titolo nel modello**: come la sezione si chiama nello schema.
- **Riconosce**: l'espressione regolare che riconosce il titolo omologo nei documenti.
- **↑ ↓** cambiano l'ordine: l'ordine della tabella è l'ordine atteso; le sezioni fuori ordine nei documenti
  diventano *inversioni*.
- **✕** toglie la sezione.
- **Documenti**: dopo una prova, quanti documenti riconoscono la sezione (verde oltre il 60%, arancio tra 30 e
  60%, rosso sotto).

### Come scrivere le espressioni

L'espressione si applica al **titolo** del documento (non al testo), dopo averlo portato **in maiuscolo e senza
accenti**: «Modalità di presentazione» diventa `MODALITA DI PRESENTAZIONE`.

| Esigenza | Espressione |
|---|---|
| una parola, anche con suffissi diversi | `\bFABBISOGN` (fabbisogno, fabbisogni) |
| più modi di chiamare la stessa sezione | `LAVORO AGILE\|SMART WORKING\|\bPOLA\b` |
| parole vicine ma non attaccate | `CRITERI\w*\W+(?:\w+\W+){0,2}?AGGIUDICAZ` (criteri di aggiudicazione, criterio dell'aggiudicazione) |
| escludere un contesto | `(?<!CORRUTTIVI E )\bTRASPARENZA\b` (la trasparenza da sola, non «rischi corruttivi e trasparenza») |
| solo se il titolo è tutto lì | `^[\d.\s\W]*MONITORAGGIO\s*$` |

Due regole del riconoscimento da tenere a mente:

- se più sezioni riconoscono lo stesso titolo, vince quella la cui espressione cade **più vicino all'inizio**
  del titolo («Valore pubblico, performance e anticorruzione» è *valore pubblico*, non *performance*);
- ogni sezione del modello si assegna **una sola volta** per documento: il primo titolo che la riconosce.

Ogni modifica rilancia la prova da sola, se la cartella di prova è indicata: si vede subito se un'espressione
riconosce di più o di meno.

### La prova sul corpus

![Documenti × sezioni e titoli frequenti senza sezione](img/lab_modelli_prova.png)

- **Documenti × sezioni**: una riga per documento, una colonna per sezione. Quadrato pieno = riconosciuta, vuoto
  = mancante; a destra il numero di inversioni d'ordine. Sotto la linea tratteggiata, i documenti che restano
  fuori dall'analisi per troppe poche sezioni.
- **Titoli frequenti senza sezione**: titoli che ricorrono in molti documenti ma che nessuna sezione riconosce.
  **+ aggiungi** li trasforma in una nuova sezione (in fondo alla tabella: spostala nella posizione giusta).
  Un titolo frequente e sostanziale qui segnala una sezione che manca al modello, oppure un'espressione troppo
  stretta.

### Salvare e usare

- **Salva nella libreria**: scrive `id.json` nella tua cartella dei modelli (`~/.bisso/modelli/`, oppure quella
  indicata dalla variabile d'ambiente `BISSO_MODELLI`). I modelli distribuiti con BISSO non vengono mai
  modificati: salvarne uno crea una tua copia con lo stesso id, che prende il posto dell'originale.
- **Salva e usa per l'analisi**: salva, torna alla vista *Corpus* con il modello selezionato e, se la cartella
  dell'analisi è vuota, ci copia la cartella di prova.

Un modello è un file JSON leggibile: si condivide copiandolo nella cartella dei modelli di un collega.

### Un solo formato per fascicoli e corpus

Lo stesso file serve ai due modi. Nel corpus contano le **sezioni** (i punti omologhi); nel fascicolo gli
**elementi** (i contenuti attesi, con l'obbligo da cui vengono e la citazione della fonte). Un modello può avere
entrambi; se ne ha uno solo, l'altro si ricava:

- da un modello con sole sezioni (i bandi tipo, il PIAO) si ricavano gli elementi: si può quindi confrontare un
  singolo documento con il bando tipo o con lo schema del PIAO;
- da uno schema di fascicolo con *parti* ed *elementi* (come quello scritto per una relazione di commessa) si
  ricavano le sezioni dalle parti: lo schema diventa un modello per un corpus di relazioni dello stesso tipo.

Per portare uno schema nella libreria: indicalo nell'editor come *documento di riferimento* (un file `.json` si
apre per intero, con gli elementi) oppure da riga di comando `bisso modelli --importa schema.json --categoria
istruttorie`. I percorsi dei documenti del caso scritti nello schema (`documento`, `precedente`, `fonti_file`)
non entrano nel modello: appartengono al caso, non allo schema, e possono essere riservati.

```json
{
 "id": "piao-2022",
 "nome": "PIAO DM 132/2022",
 "dominio": "pa",
 "categoria": "programmazione",
 "famiglia": "PIAO",
 "estrazione": "forma",
 "fonte": "https://www.normattiva.it/eli/stato/DECRETO/2022/06/30/132/ORIGINAL",
 "sezioni": [
  {"chiave": "anagrafica", "titolo": "Scheda anagrafica dell'amministrazione", "riconosci": "ANAGRAFIC"},
  {"chiave": "valore_pubblico", "titolo": "Valore pubblico", "riconosci": "VALORE PUBBLICO"}
 ]
}
```

## 4. Le opzioni dell'analisi

| Opzione | Cosa fa | Quando cambiarla |
|---|---|---|
| **Morfometria con landmark** | Procrustes generalizzata, griglie thin-plate spline, componenti principali | spegnila solo per accorciare prove ripetute |
| **Massima parsimonia** | albero con il minor numero di cambiamenti (Fitch), indici CI e RI | — |
| **Massima verosimiglianza (Mkv)** | albero più probabile secondo il modello Mk con correzione per i soli caratteri variabili (Lewis 2001) | è la parte più lenta: spegnila nelle prove |
| **Median-joining network** | rete con i vettori mediani (Bandelt et al. 1999): mostra le copie da più fonti che un albero non può rappresentare | — |
| **Linkage disequilibrium** | quanto i blocchi copiati viaggiano insieme | — |
| **Selezione sulle clausole (dN/dS)** | obblighi cambiati nei punti che la famiglia tiene fermi | spegnila per corpus senza testo comune |
| **ε del network** | rilassamento: 0 = rete più semplice; valori alti aggiungono collegamenti alternativi | alzalo (5, 10) per vedere percorsi alternativi; se la rete esplode, la costruzione si ferma e la console lo dice |
| **Max mediani** | tetto ai vettori mediani | — |
| **Documento da collocare** | un documento esterno al corpus da mettere a confronto con la popolazione (vedi sopra) | vuoto per l'analisi del solo corpus |
| **Bootstrap** | repliche per il sostegno dei nodi; ogni replica rifà MP e ML | almeno 200 per i risultati; 2–20 per le prove |
| **Partenze MP** | ricerche indipendenti dell'albero più parsimonioso | più partenze = meno rischio di ottimo locale |
| **Seme** | rende ripetibili bootstrap e ricerche | cambialo per verificare che i risultati non dipendano dal caso |
| **Processi** | processori usati dal bootstrap (vuoto = tutti) | riducilo se il computer serve ad altro |
| **Caratteri** | quali famiglie entrano nella matrice: blocchi di testo copiati, presenza delle sezioni, ordine delle sezioni, difetti di struttura | solo blocchi = genealogia delle copie; solo struttura = somiglianza di impianto |
| **Animazione di Procrustes rallentata** | rende visibile la convergenza dell'allineamento | spegnila per guadagnare qualche secondo |

**Avvia l'analisi** parte; **Ferma** interrompe alla prima occasione utile.

## 5. Come leggere i pannelli

I pannelli si riempiono man mano che l'analisi procede: la console in fondo registra ogni passo.

### Scheletri

Ogni riga è un documento appena letto: le sezioni lungo il testo, una barra per sezione, colorate per sezione del
modello (grigio scuro = sezione propria del documento, senza omologo). Il pallino rosso indica un difetto di
struttura (numerazione saltata o doppia, sezioni fuori ordine). Già qui si vedono le famiglie: documenti con la
stessa sequenza di colori hanno lo stesso impianto.

### Landmark e griglia

Ogni sezione è un punto: in orizzontale dove cade nel testo, in verticale quanto è estesa (scala logaritmica,
pesata). L'animazione mostra l'allineamento di Procrustes: i documenti si sovrappongono e convergono sul
**consenso**. Scegliendo un documento nel menu si vede la **griglia di deformazione** (thin-plate spline) che
porta il consenso sulla sua forma: le zone stirate o compresse indicano sezioni cresciute o ridotte. Il cursore
*amplificazione* esagera la deformazione per renderla leggibile. In alto: distanza di Procrustes dal consenso ed
energia di flessione (quanto la deformazione è localizzata).

### Confronto fra testi

![Confronto fra quattro PIAO: in azzurro i brani in sede, in arancio quelli spostati](img/lab_confronto.png)

I documenti sono colonne, con le sezioni colorate come negli scheletri. Ogni **nastro** collega un tratto di testo
identico (almeno 8 parole di fila) dal documento di sinistra a quello di destra. I nastri compaiono dall'alto in
basso mentre il confronto procede, e il contatore sotto il grafico dice quanta parte del primo testo si trova
nel secondo.

| Colore | Significato |
|---|---|
| **azzurro, in sede** | il tratto sta nella stessa sezione omologa nei due documenti: copia ordinata, dal modello o da un antenato comune |
| **arancio, spostato** | il tratto sta in sezioni diverse: testo riusato altrove, il segnale più interessante |
| **grigio, fuori modello** | almeno un capo cade fuori dalle sezioni riconosciute (premesse, tabelle, allegati) |

All'avvio il laboratorio sceglie da solo i documenti più legati dai blocchi copiati. Per confrontarne altri:
togli quelli presenti (clic sul nome), aggiungine dal menu **+ documento** (fino a sei) e premi **Confronta**.
Passando sopra un nastro si leggono lunghezza, sezioni di partenza e di arrivo e l'inizio del brano; sotto il
grafico, i brani più lunghi (passandoci sopra si evidenzia il nastro).

Attenzione: *spostato* dipende dalle sezioni riconosciute. Se un documento non ha il titolo di una sezione, il
suo testo finisce nella sezione precedente e i tratti risultano spostati anche se non lo sono. Prima di
concludere, controlla gli scheletri dei due documenti.

### Selezione sulle clausole (dN/dS)

![Selezione sulle clausole: ω per sezione e lista dei documenti da leggere](img/lab_selezione.png)

In genetica una mutazione è *sinonima* se non cambia la proteina e *non sinonima* se la cambia; il rapporto fra i
due tassi (ω = dN/dS) dice se un gene è conservato (ω < 1) o sta cambiando funzione (ω > 1). BISSO fa lo stesso
con le clausole:

| Classe | Cosa comprende |
|---|---|
| **non sinonima (N)** | ciò che cambia un obbligo: soglie e quantità, termini in giorni, percentuali, negazioni, «deve/può», «almeno/massimo», «a pena di esclusione», «solo» |
| **sinonima (S)** | ogni altra parola: cambia la forma, non l'obbligo («deve» → «dovrà» è sinonima) |
| non contano | anni, date, codici (CIG, CUP, CPV, protocolli), numerazione dei paragrafi, rinvii normativi (contati a parte) |

Si contano solo nei **siti conservati**: punti del testo (le quattro parole che precedono) che almeno l'80% dei
documenti completa con lo stesso valore. Lì la famiglia non varia, quindi uno scostamento è una scelta di chi ha
scritto quel documento. Dove la famiglia varia (l'importo, la durata, l'oggetto: i *parametri* del modello) le
differenze sono attese e non contano. Un obbligo **tolto** conta quando il resto della frase coincide con quello
della famiglia («il concorrente presentare» al posto di «il concorrente deve presentare»).

- **A sinistra**: ω per sezione. Barre azzurre (ω < 1): la sezione è copiata fedelmente; rosse (ω > 1): fra i
  documenti cambiano più gli obblighi che le parole. Nei 62 disciplinari CNR quasi tutte le sezioni sono
  conservate; sopra 1 ci sono le premesse, il criterio di aggiudicazione e l'offerta economica, cioè le parti in
  cui ogni gara fissa i suoi numeri.
- **A destra**: i documenti e le sezioni con più obblighi cambiati rispetto all'atteso (dal tasso della famiglia,
  calcolato senza il documento, e da quanto il documento riscrive quella sezione), con il valore della famiglia e
  quello del documento. Il pallino ● segnala un risultato significativo dopo la correzione di Benjamini–Hochberg.

È una **lista di lettura, non un verdetto**: uno scostamento può essere legittimo (nei disciplinari CNR, al primo
posto c'è una gara che fissa la stipula entro 35 giorni invece dei 60 di tutte le altre, cosa che la norma
consente) oppure un falso positivo del contesto breve (due frasi diverse che cominciano con le stesse quattro
parole). Sul banco di mutazioni (`bisso selezione corpus/ --banco 200`): con cinque obblighi cambiati in una
sezione, la sezione è la prima del documento nell'84% dei casi e nel primo 1% di tutto il corpus nel 92%; con un
obbligo solo, nel 52%; le parole cambiate (S) non producono segnalazioni. Il metodo richiede un **testo comune**:
sui PIAO di enti diversi, che condividono la struttura ma non le frasi, non trova siti conservati e non dice nulla.

### Cladogramma

![Cladogramma con sostegni MP/ML, gruppi e scala](img/lab_cladogramma.png)

Le tre curve in alto seguono le ricerche in tempo reale: lunghezza dell'albero MP (scende), verosimiglianza ML
(sale), repliche bootstrap completate.

- **Foglie**: codice uniforme e quadratino del colore della categoria (vedi *Foglie*); passando sopra compare il
  nome completo.
- **Numeri sui nodi**: `MP/ML`, la percentuale di repliche bootstrap in cui il gruppo compare con la massima
  parsimonia e con la massima verosimiglianza. In grassetto quando entrambi raggiungono 70. Sotto 50 il nodo non
  è sostenuto: quei documenti non si raggruppano in modo affidabile.
- **Lunghezze dei rami** e **barra di scala**: cambiamenti attesi per carattere. Un ramo lungo indica un documento
  molto riscritto rispetto ai suoi vicini.
- **Gruppi** (bande colorate e lettere A, B, …): cladi con sostegno ML ≥ 70 e almeno tre documenti, non annidati.
- **Radice**: il modello ufficiale, se usato come taxon esterno.

Lettura corretta: due documenti nello stesso gruppo condividono brani che gli altri non hanno, quindi uno deriva
dall'altro o da una fonte comune. L'albero non dice **chi** ha copiato da chi: la direzione si cerca nelle date e
nel confronto fra testi. I rami profondi tra gruppi diversi hanno di solito sostegno basso: è normale quando enti
diversi scrivono in modo indipendente.

### Median-joining network

![Network e linkage disequilibrium](img/lab_rete_ld.png)

Nodi colorati = documenti (a torta se più documenti sono identici per i caratteri scelti); punti scuri =
**vettori mediani**, cioè documenti intermedi non osservati (una bozza, un modello locale, una versione non
pubblicata). Le maglie chiuse indicano copia da più fonti: un documento che prende metà del testo da uno e metà
da un altro non può stare su un solo ramo. La disposizione si assesta in tempo reale; la lunghezza dei
collegamenti è proporzionale ai caratteri che cambiano.

### Linkage disequilibrium

La matrice r² tra i blocchi copiati, nell'ordine in cui compaiono nel testo: i quadrati chiari lungo la diagonale
sono blocchi che viaggiano insieme (copiati in un'unica operazione). Il grafico sotto mostra come l'associazione
cala con la distanza nel testo, e la quota di coppie **incompatibili** con un solo albero (test dei quattro
gameti). Una quota alta dice che il corpus è fatto di copie da più fonti: allora il network è più fedele del
cladogramma.

### Foglie

La tabella dei codici: codice, categoria, anno, modello assegnato, gruppo e nome completo del file, con la
legenda dei colori. È il riferimento per leggere cladogramma, network e confronto.

### Console

Il registro dell'analisi: documenti letti ed esclusi (con il motivo), modello assegnato, caratteri della
matrice, indici degli alberi, avanzamento del bootstrap, gruppi trovati, errori.

## 6. Esiti e file

A fine analisi compaiono i link agli esiti, salvati in `lab_esiti/<data-ora>/` (o nella cartella indicata con
`--out`):

| File | Contenuto |
|---|---|
| `report.html` | report statico, apribile e condivisibile senza il laboratorio: indicatori, cladogramma, gruppi, codici delle foglie, confronto fra testi, network, linkage disequilibrium, morfometria, metodi e limiti |
| `matrice.nex` | la matrice dei caratteri in formato NEXUS, per rifare l'analisi con altri programmi |
| `albero_ml.nwk`, `albero_mp.nwk` | gli alberi migliori in formato Newick, con i sostegni |
| `risultati.json` | tutti i numeri, per elaborazioni successive |

**Verifica indipendente**. MP e ML sono implementate in BISSO; prima di una pubblicazione conviene ripeterle con
programmi di riferimento sulla stessa matrice, per esempio:

```bash
iqtree2 -s matrice.nex -m MK+ASC -B 1000     # se segnala colonne costanti, usa -m MK
paup                                          # execute matrice.nex; hsearch; bootstrap nreps=1000
```

## 7. Riga di comando

Le stesse analisi senza interfaccia:

```bash
bisso                                           # l'applicazione: pagina d'avvio, fascicolo e corpus
bisso modelli                                   # elenca i modelli (distribuiti e tuoi)
bisso modelli --importa schema.json             # porta uno schema di fascicolo nella libreria
bisso schema piao-2022 --documento piano.pdf    # un documento confrontato con un modello della libreria
bisso selezione gare/ --modello anac --banco 200   # dN/dS delle clausole, con il banco di mutazioni
bisso modelli piao-2022                         # stampa un modello in JSON
bisso ruoli --ruolo ciso                        # norme, determinazioni, termini e modelli per RTD, CISO, referente IA
bisso lab --corpus ~/Downloads/piao/txt --modello piao-2022 --bootstrap 200 --out esiti/piao
bisso lab --corpus gare/ --filtro "disc" --modello "ANAC bando tipo" --senza-ml --bootstrap 50
bisso lab --corpus atti/ --modello emerso --senza-esterni
```

`--modello` accetta l'id di un modello, il nome di una famiglia, `emerso`, oppure le abbreviazioni `anac`,
`anac2017`, `anac2021`, `piao`. Altre opzioni: `--min-sezioni`, `--partenze`, `--seme`, `--processi`,
`--senza-mp`, `--senza-ml`, `--senza-morfometria`, `--senza-esterni`.

## 8. Limiti e cautele

- **Un gruppo dice che i testi hanno una storia comune, non chi ha copiato**. Molti brani condivisi tra enti
  diversi vengono da fonti comuni non incluse nel corpus (norme, linee guida ANAC, modelli dei consulenti). Prima
  di parlare di copia diretta, cerca il brano nelle fonti normative.
- **Il riconoscimento delle sezioni dipende dal modello**. Una sezione «mancante» può avere solo un titolo che
  l'espressione non riconosce, o un titolo solo grafico perso nel PDF: controlla l'originale.
- **I PDF**: tabelle, intestazioni ripetute e titoli impaginati su due colonne disturbano l'estrazione. Se un
  documento esce strano negli scheletri, estrai il testo a parte e salvalo come `.txt` accanto al PDF.
- **Sostegni bassi non sono errori**: dicono che i dati non bastano a decidere. Non interpretare i nodi sotto 50.
- **Il bootstrap misura la stabilità rispetto ai caratteri, non la correttezza del modello**: un modello sbagliato
  può dare gruppi stabili ma privi di senso. Per questo si prova il modello prima (sezione 2).

## 9. Problemi frequenti

| Problema | Causa probabile e rimedio |
|---|---|
| «servono almeno 4 documenti leggibili» | cartella sbagliata, filtro troppo stretto, PDF senza testo (scansioni) o `pdftotext` mancante |
| molti documenti esclusi per poche sezioni | modello non adatto al corpus: provalo nella vista *Modelli*, usa la famiglia o il modello emerso |
| un documento ha sezioni assurde negli scheletri | allegati o sommario scambiati per titoli: separa gli allegati o correggi il `.txt` |
| il network «interrotto: rete troppo reticolata» | ε troppo alto per un corpus molto reticolato: torna a 0 |
| l'analisi è lenta | riduci il bootstrap per le prove, spegni ML, riduci il numero di documenti con il filtro |
| la porta 8765 è occupata | `bisso --porta 8790` (o `bisso app --porta 8790`) |
| «nessun carattere informativo» | i documenti non condividono brani che altri non abbiano e non differiscono nella struttura: con documenti identici o tutti diversi non c'è un albero da costruire |
| il modello salvato non compare nel menu | è salvato in un altro ambito, oppure il JSON non è valido: riaprilo nell'editor, che mostra gli errori |
