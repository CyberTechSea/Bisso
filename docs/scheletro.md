# Morfometria dello scheletro

`bisso scheletro <cartella>` legge una cartella di disciplinari (PDF o testi estratti) e produce
`scheletro.json` e `morfospazio.html`.

## Metodo in breve

1. **Titoli.** Si leggono i titoli di primo livello del corpo, non quelli dell'indice. Un titolo è una riga
   numerata in maiuscolo, eventualmente spezzata su due righe. Si tiene la catena più lunga che parte da 1 e
   cresce al più di 3. Sono esclusi:
   - le celle di tabella che vanno a capo;
   - le righe con colonne numeriche;
   - le voci di elenco in minuscolo.

   Se i titoli numerati sono meno di sei, il documento viene letto per soli titoli e segnalato con
   «numerazione implicita».
2. **Omologia.** A ogni titolo si assegna la sezione del modello riconosciuta più vicino all'inizio del titolo.
   I modelli sono il bando tipo ANAC n. 1/2017 (26 sezioni) e il n. 1/2021 (30 sezioni, procedura telematica).
   Per ogni documento si sceglie il modello con il punteggio più alto: sezioni riconosciute, meno due volte le
   inversioni, meno le sezioni senza omologo.
3. **Coordinate.** Ogni sezione diventa un punto con x = centro della sezione nel testo e
   y = 0,25 · log2(k · estensione). Il peso 0,25 è dichiarato: un raddoppio della sezione vale quanto uno
   spostamento di un quarto del testo.
4. **GPA.** L'allineamento elimina traslazione e scala, ma non la rotazione, perché gli assi hanno significato. I
   punti mancanti sono stimati in modo iterativo dal consenso, portato nel sistema del documento usando i punti
   presenti.
5. **Statistiche.**
   - distanza di Procrustes dal consenso;
   - componenti principali (PCA);
   - allometria: R² della PC1 e della distanza contro log(caratteri);
   - forme anomale: distanza oltre mediana + 3·MAD;
   - griglia TPS ed energia di flessione (Bookstein 1989).
6. **Filogenesi delle copie.** Si usano gli 8-grammi di parole presenti in almeno 2 documenti e al più in un
   terzo. La distanza è 1 − Jaccard; l'albero si costruisce con UPGMA ed è esportato in formato Newick.
7. **Banco di mutazioni** (`--banco N`). Per ogni documento si iniettano N difetti di ciascun tipo:
   - salto di numerazione;
   - doppione;
   - scambio di due sezioni;
   - sezione tolta con rinumerazione.

   Si conta quanti ne vengono ritrovati. I difetti già presenti nell'originale non contano.

## Risultati sul corpus CNR (62 disciplinari, 2019–2023)

L'elenco dei 62 disciplinari, con URL e impronte SHA-256, è in
`dimostrazioni/struttura/cnr62/elenco.tsv`. `scarica_pdf.sh` riscarica gli originali e ne verifica le impronte.

- **Allineamento.** 49 disciplinari sono allineati su 25 punti omologhi: 40 sul modello 2017 e 9 sul modello 2021.
  I 13 restanti sono lettere d'invito e disciplinari semplificati di procedure negoziate (RdO MePA). Non seguono
  nessuno dei due modelli.
- **Morfospazio.**
  - Varianza: PC1 24,3%, PC2 15,6%, PC3 12,7%.
  - Allometria: la lunghezza spiega il 2% della PC1 e il 23% della distanza dal consenso.
  - Nessuna forma anomala.
- **Difetti di numerazione: 5, tutti verificati sul testo.**

  | Disciplinare | Difetto |
  | --- | --- |
  | IRET 8701999CBC | manca la sezione 7 |
  | USG 7912729E86 | manca la sezione 11 |
  | IRET 8235632286 | manca la sezione 25 |
  | DIP 27475 | numero 17 usato due volte |
  | UFW 10728 | numero 22 usato due volte, anche nella rettifica |

  La prima esecuzione ne segnalava 15. I 10 falsi venivano dall'estrazione del testo: accento combinante,
  virgolette, titoli giustificati, righe di tabella in maiuscolo.
- **Ricordo per mutazione** (10 per documento e tipo, seme 7):

  | Difetto iniettato | Ritrovati |
  | --- | --- |
  | salto | 448/450 |
  | doppione | 460/460 |
  | scambio | 359/360 |
  | sezione tolta | 445/447 |

- **Copie.** Il vicino più prossimo appartiene allo stesso anno nel 63% dei casi e allo stesso istituto nel 45%;
  entrambe le quote hanno p < 0,001 con 10.000 permutazioni.

Il morfospazio è uno strumento di misura, non un'affermazione biologica: l'omologia qui è una questione di
redazione, non di discendenza, e l'albero stima chi ha copiato da chi.
