# Stato dell'arte e posizionamento

Verifica delle opere citate nel documento di posizionamento iniziale, eseguita il 27/11/2026.

## Opere verificate

| Opera | Esiste | Cosa fa davvero | Distanza da BISSO |
|---|---|---|---|
| [HADES](https://arxiv.org/abs/2302.13099) (2023) | sì | Confronta documenti con struttura simile: topic modelling, riassunti, parole chiave, app web interattiva | Esplorativo, nessuna prova verificabile |
| [Multi-document Cohesion Network Analysis](https://distantreader.org/stacks/cord/cord-0046910-4b5lpl2g.txt) | sì | Grafo di coesione multi-livello con legami lessicali e di coreferenza, intra e inter-testuali | Coesione, non consistenza |
| [MUNCoDA](https://doi.org/10.1016/j.mex.2020.100902) (2020) | sì | Reti multilivello di coppie di parole per confrontare documenti dello stesso ambito, anche su informazioni incoerenti | Somiglianza lessicale, nessuna prova puntuale |
| [TIARA 2.0](https://doi.org/10.1007/s10579-021-09566-0) (2021) | sì | Strumento di annotazione di struttura discorsiva e argomentativa, riordino e modifica di frasi | Annotazione manuale, non diagnosi |
| [Ollivier–Ricci e coesione testuale](https://doi.org/10.3390/stats9020025) | sì | Grafo di similarità tra frasi, curvatura per profili strutturali lungo un asse retorico | Misura di coesione, non verificabile riga per riga |
| [Entity grid su abstract e saggi](https://sol.sbc.org.br/index.php/sbie/article/download/26767/26586) | sì | Accuratezza 88% su abstract, inferiore sui saggi | Conferma che la coerenza dipende dal genere |
| [Discourse Coherence in the Wild (GCDC)](https://arxiv.org/abs/1805.04993) | sì | Corpus e modelli di coerenza su testi reali | Corpus utile per uno strato esplorativo |
| [Semantic Comparer](https://pypi.org/project/semantic-comparer/) | sì | Allineamento di paragrafi con Smith-Waterman e sentence transformers | Componente riusabile per allineare versioni |
| [Multi-Document Graph Visualizer](https://academicworks.cuny.edu/gc_etds/6196) (2025) | sì | Tesi magistrale: grafi, topic, riduzione dimensionale su grandi corpora | Esplorativo |
| [Docsie Compare](https://www.docsie.io/compare/) | sì | Confronto di 2–6 fonti, controllo rispetto a requisiti, matrice di tracciabilità con citazioni esatte | Il concorrente più vicino: vedi sotto |
| [Story2Proposal](https://arxiv.org/abs/2603.27065) (2026) | sì | Generazione di manoscritti governata da un «contratto» strutturale | Genera, non verifica documenti esistenti |
| Convera, LuminaConc, CohesionNet, «tesi 2025 LLM contro Neural Entity Grid» | non verificati | Non trovati con ricerche mirate, o citati senza titolo | Da verificare o togliere prima di una pubblicazione |

## Lavori recenti che il documento non citava

Il documento iniziale sottostima quanto sia affollata, nel 2026, la verifica delle citazioni nei manoscritti:

- [RefLens](https://ojs.aaai.org/index.php/AAAI/article/view/42361/46322) (AAAI 2026): verifica delle citazioni basata su citazioni dirette dalle fonti.
- [RefVerifier](https://arxiv.org/abs/2609.07652): verifica semi-automatica delle affermazioni citate, 71% di accordo sui verdetti.
- [Peerispect](https://arxiv.org/abs/2604.17667) (SIGIR 2026) e [Peerify](https://arxiv.org/abs/2609.25046): verifica delle affermazioni dei revisori contro il manoscritto.
- [CiteVahti](https://pypi.org/project/citevahti/): locale, registro verificabile delle decisioni, ricerca su PubMed, OpenAlex, Semantic Scholar e Crossref.
- [GNAT](https://arxiv.org/abs/2311.03627): allineamento narrativo con Smith-Waterman e p-value per la significatività degli allineamenti.

Per la definizione di coerenza come coesione, consistenza e rilevanza: [arXiv:2310.00598](https://arxiv.org/abs/2310.00598).

## Valutazione critica del documento di posizionamento

**Cosa regge.** La mappa delle aree vicine è in gran parte corretta; l'indicazione di restringere il dominio,
di formalizzare una teoria della coerenza con vincoli non compensabili e di validare con utenti e metriche
(precisione, richiamo, tempo, accordo, SUS, NASA-TLX) è giusta.

**Cosa va corretto.**

1. *Coerenza e consistenza sono confuse.* Le misure di coesione non producono prove controllabili e cambiano con
   il genere. Il contributo difendibile è la **consistenza verificabile**: ogni rilievo con prove che esistono o non
   esistono nel testo.
2. *Lo spazio nei manoscritti è più stretto di quanto scritto.* Nel 2026 esistono già diversi strumenti di verifica
   delle citazioni. La modalità revisore resta utile, ma non è dove sta la novità.
3. *Docsie è sottovalutato.* Fa già tracciabilità dei requisiti con citazioni esatte, ma è un servizio commerciale
   in cloud: non adatto a fascicoli riservati della PA né a manoscritti in revisione.
4. *Dodici livelli per un MVP sono troppi.* BISSO 0.3 parte da nove tipi con vincoli critici, e ne aggiunge solo
   se il banco di prova li giustifica.
5. *La validazione costa troppo come proposta.* Un corpus annotato da esperti è lento e caro. Il banco di prova a
   mutazioni dà una prima validazione automatica e ripetibile, e ha già prodotto una scelta di progetto (le ancore).

## Dove sta il contributo

Software aperto, locale e riproducibile per la **consistenza verificabile** di fascicoli e gare della PA, con:

- prove ancorate, verificate in codice e mai dal modello;
- vincoli critici non compensabili e percorso di revisione;
- traccia degli eventi riproducibile e rielaborabile con altri algoritmi e soglie;
- validazione a mutazioni come metodo, non solo come test.

Domanda di ricerca: *una verifica visiva con prove ancorate e vincoli non compensabili riduce gli errori mancati e
i falsi allarmi rispetto alla lettura lineare e a un assistente LLM senza verifica, a parità di tempo?*
