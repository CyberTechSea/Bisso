# Metodo

## Principio

BISSO separa chi **propone** da chi **verifica**. Un rilievo può venire da un analista, da un modello linguistico
o da un rilevatore deterministico; in tutti i casi passa dallo stesso verificatore, scritto in codice e senza modelli.
Un rilievo è verificato solo se:

1. ogni citazione esiste nel documento indicato, al livello di rigore scelto;
2. ogni assenza dichiarata (un termine che non deve comparire) è confermata.

La grafica mostra soltanto eventi registrati nella traccia dell'esecuzione (`traccia.jsonl`).

## Coerenza, consistenza, coesione

La letteratura distingue tre condizioni della coerenza testuale: coesione (i legami formali tra frasi),
consistenza (assenza di contraddizioni) e rilevanza. BISSO lavora sulla **consistenza verificabile** e sul
**radicamento delle affermazioni nelle prove**. Le misure di coesione (entity grid, grafi di similarità,
curvatura) dipendono molto dal genere testuale e non producono prove controllabili: potranno entrare come strato
esplorativo, mai come base di un rilievo critico.

## Tassonomia e vincoli critici

| Tipo | Critico | Esempio |
|---|---|---|
| Incoerenza numerica | sì | una somma che non torna; lo stesso importo con due valori |
| Contraddizione | sì | ripristino «entro 4 ore» e «entro 8 ore lavorative» |
| Statistica riportata | sì | p-value incompatibile con la statistica e i gradi di libertà |
| Fonte citata | sì | DOI inesistente, lavoro ritrattato |
| Requisito non coperto | sì, se obbligatorio | nessuna formulazione del requisito nell'offerta |
| Rinvio pendente | no | «Tabella 3» citata ma mai definita |
| Clausola sfavorevole | no | tetto alle penali |
| Dipendenza implicita | no | indirizzi IP che restano del fornitore |
| Terminologia | no | stesso concetto con nomi diversi |

Non esiste un punteggio globale di coerenza: un vincolo critico violato e verificato non si compensa con altri
rilievi positivi. I rilievi dei rilevatori euristici (importi, GRIM) sono marcati «da verificare» e non diventano
critici da soli. Il **percorso di revisione** ordina il lavoro: critici verificati, poi gravità e tipo, infine i
respinti.

## Livelli di rigore

| Livello | Algoritmo | Tollera |
|---|---|---|
| identico | ricerca esatta | niente |
| normalizzato | ricerca esatta dopo normalizzazione Unicode, apostrofi, spazi, sillabazione | tipografia |
| tollerante | allineamento semi-globale di Sellers (distanza di modifica minima su qualunque tratto del testo), punteggio 1 − d/m | refusi, OCR |
| parafrasi | indice di Jaccard su frammenti di 5 caratteri, a finestre | parole spostate o sostituite |

### Ancore

Nei livelli tolleranti valgono due vincoli: i **numeri** della citazione devono comparire identici e nello stesso
ordine nel tratto trovato; le **negazioni** (non, nessuno, mai, senza, né…) devono coincidere. Il banco di prova
mostra perché: senza ancore il livello tollerante accetta «42.250» al posto di «42.350» e «non garantisce» al posto
di «garantisce», perché una cifra o una parola cambiano il senso ma non la somiglianza.

## Banco di prova a mutazioni

Come nel mutation testing del software, si modificano i documenti nel punto citato e si osserva la risposta:

- devono restare **accettate**: nessuna modifica, modifica tipografica, refuso;
- devono essere **respinte**: cifra cambiata, negazione inserita o tolta, passo cancellato.

Per i rilevatori si iniettano errori noti (p-value alterato, rinvio a una tabella inesistente) e si contano quelli
ritrovati e i falsi allarmi sul testo originale. La verità è nota per costruzione: non serve annotazione manuale.
I risultati sugli esempi sono in [banco_esempi.md](banco_esempi.md).

## Fonti aperte

Verso l'esterno escono solo identificativi (DOI, URI di norme, nomi di specie). Ogni risposta è salvata in cache con
la data di consultazione; con `--offline` si lavora solo dalla cache, e l'analisi resta ripetibile.

## Riproducibilità

`risultati.json` contiene versione, impostazioni, impronte sha256 dei documenti, rilievi con prove e percorso di
revisione. `traccia.jsonl` contiene ogni evento con tempi e posizioni. Stessi file, stessa versione, stesse
impostazioni: stessi esiti.

## Aggiunte della versione 0.4

### Massimi impossibili (Samuelson)
Per n osservazioni con media m e deviazione standard campionaria s vale |x − m| ≤ s·(n−1)/√n
(Samuelson, 1968, *Journal of the American Statistical Association* 63: 1522–1525). Il rilevatore applica la
disuguaglianza a ogni «media ± DS … massimo/minimo X» con gli arrotondamenti a favore e riporta il più piccolo n
compatibile. Se supera il numero di campioni dichiarato, il valore è impossibile per quel n.

### Numerosità implicita delle medie complessive
Estensione di GRIM (Brown & Heathers, 2017) ai dati aggregati: dati i valori arrotondati della media complessiva e
delle medie dei sottogruppi, si cercano le numerosità intere compatibili. Più medie dello stesso insieme di dati
che tornano con una numerosità diversa da quella dichiarata indicano quale n è stato davvero usato nei calcoli.

### Prove esterne
Un rilievo può dipendere da una fonte esterna (registro UE, Normattiva, WoRMS, Crossref). La risposta entra nel
rilievo come prova datata e resta in cache voce per voce: il rilievo è verificato solo se la prova esterna lo
conferma e le citazioni esistono nel testo. Senza risposta (rete assente, voce non in cache) il controllo è
registrato come «non consultato», mai come conforme.

### Ruoli e criticità
Ogni rilievo appartiene al documento della sua prima prova (l'affermazione messa in discussione). I vincoli
critici si contano sul documento principale e sui suoi allegati; quelli degli altri documenti del fascicolo
compaiono come «critici nel fascicolo». Le osservazioni di terzi (tipo `osservazione`) non sono mai critiche:
il report dice se le prove le confermano o le smentiscono.
