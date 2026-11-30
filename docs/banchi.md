# Banco di 10 gare CNR tenute da parte — 27/11/2026

## Protocollo
- Estrazione: 13 gare idonee (disciplinare + capitolato pubblicati) tra quelle indicizzate dall'archivio URP-CNR;
  10 sorteggiate con seme 1795819902 (sorteggio.json). Esclusi i due casi già usati (CIG 8858269AD2, 8350076CB0).
- Codice congelato prima di aprire i documenti: impronta in impronta_codice.txt. Nessun documento letto prima
  dell'analisi.
- 25 PDF originali, impronte sha256 in impronte_pdf.txt. Copia sul Mac in ~/Downloads/bisso_banco_cnr.
- Classificazione a mano di ogni rilievo leggendo il testo originale: vero difetto / rinvio a un allegato non
  caricato (informativo) / falso allarme.

## Alla cieca (codice congelato)
- 1 gara su 10 ha fatto fermare l'analisi: un importo scritto «€ 7,000,00» mandava in errore la lettura dei
  numeri. Corretto (solo la lettura dei numeri) e rilanciato.
- 54 rilievi: 14 veri (9 difetti distinti), 11 rinvii ad allegati non caricati, 29 falsi allarmi.
  Precisione sui difetti: 14/54 = 26%.

Difetti veri trovati:
| Gara | Difetto |
|---|---|
| AdR_NA1_8830390C57 | CIG scritto con 11 caratteri («88830390C57»: una cifra in più) |
| AdR_NA1_8830390C57 | campo di Word rotto («Errore. L'origine riferimento non è stata trovata») |
| DSUSPC_8797176B48_8797178CEE | indice sfasato: manca il §19 «Apertura e valutazione delle offerte economiche» |
| DSUSPC_8797176B48_8797178CEE | capitolato: due paragrafi numerati 2.2.1 |
| IIT_3576, IIT_3824, IIT_5604 | «penali di cui all'articolo 16 del presente contratto»: l'articolo non esiste (stesso modello di capitolato IIT) |
| IIT_5604 | indice con «Errore. Il segnalibro non è definito» |
| IMM_7531 | indice con «Errore. Il segnalibro non è definito» |

Falsi allarmi, per origine: importi nella stessa tabella per voci diverse (11), didascalie «Tabella N» da sole
su una riga non riconosciute (8), righe di tabella prese per titoli nel confronto con l'indice (5, più 5 copie
dello stesso sfasamento), motore di confronto (5 su 5: numeri di paragrafo, codici fiscali di enti diversi,
parte contro totale, scomposizioni tra parentesi).

## Dopo le correzioni (non più alla cieca)
24 rilievi: 10 veri (9 difetti), 11 allegati non caricati, 3 falsi allarmi. Nessuna regressione sui casi
di controllo (CNR-IIT 8858269AD2, CNR-DIP 8350076CB0, Parcels e alcuni fascicoli reali non pubblici).

## Limiti
- Il richiamo (difetti mancati) non è misurato: richiederebbe di leggere per intero le 10 gare (circa 400 pagine).
- Il motore di confronto trova un riscontro per 3 valori del principale su 796: disciplinare, bando e capitolato
  chiamano le stesse grandezze con nomi diversi («entità dell'appalto», «importo a base di gara») e il
  dizionario dei concetti non li conosce.

# Banco sul codice: MS-DOS 2.0 e 4.0 (microsoft/ms-dos, licenza MIT) — 28/11/2026

Commit 2d04cacc5322951f187bb17e017c12920ac8ebe2. Impronta del codice BISSO prima del lancio in impronta_codice.txt.
Prima del lancio sono state aggiunte solo le estensioni dei file (.ASM, .INC, BASIC, Pascal…), le costanti EQU
dell'assembly e la lettura dei file con codifica DOS (cp437).

## Caso 1 — MS-DOS 2.0: documentazione (12 file .txt) contro sorgenti (99 file .ASM)
Alla cieca: 54 rilievi, 1 vero.
- Vero: le utility non concordano sulla versione massima di DOS accettata. CHKDSK, FORMAT, SYS e PRINT_v211
  dichiarano DOSVER_HIGH = 020BH (2.11), mentre DEBUG, PRINT e RECOVER dichiarano 0200H (2.00). Nell'albero
  convivono sorgenti 2.0 e 2.11.
- Falsi: 23 dal rilevatore testo-contro-codice (parole come «count», «unit», «if» prese per variabili di moduli
  qualsiasi), 17 dal rilevatore dei nomi (etichette assembly anagrammate: Saveds/Dssave), 12 dal motore di
  confronto (famiglie di costanti con nomi simili: error_invalid_*), 1 «CUP» letto in «CALL».
Dopo le correzioni (non più alla cieca): 3 rilievi (DOSVER_HIGH, quote_char 16h in EDLIN contro 22h in FIND,
un rinvio a «Figure 3» in un commento di DEBUG).

## Caso 2 — MS-DOS 4.0: definizioni condivise (INC) contro moduli DOS e CMD (459 file)
Lanciato dopo le correzioni del caso 1 (alla cieca rispetto a questo albero): 31 rilievi, circa 6 plausibili.
Dopo l'ultima correzione (ambito per programma, AH/AX, commenti): 8 rilievi.
Da guardare:
- IFSSYM.INC e SMIFSSYM.INC numerano diversamente le stesse funzioni (IFSEXECAPI 5 contro 4, IFSCRITMSG 6 contro 5).
- FASTOPEN: FASTINIT.ASM e FASTOPEN.ASM definiscono EMS_SAVE_STATE (47H contro 4FH) e EMS_RESTORE_STATE
  (48H contro 4FH) in modo diverso nello stesso programma.
- MODE: com_status 093H in MODEPARS.ASM, 03 in RESCODE.ASM.
- LFEOLSW 1 nell'include condiviso PSDATA.INC, 0 in TPARSE.ASM di COMMAND.
Falsi: un commento «Table 3/3/KK» letto come rinvio a una tabella, una durata in un commento.

## Lezione
Sul codice il confronto tra testi va ristretto ai file che si vedono davvero (stessa cartella o INCLUDE): due
programmi diversi possono usare lo stesso nome per cose diverse. Con questa regola restano poche segnalazioni, e
quasi tutte meritano uno sguardo.

## Caso 3 — ReactOS: intestazioni SDK (psdk, ddk, xdk; 751 file) e documentazione (media/doc)
Commit a5ccec99ed843493ae8d5b8a4af45b65b4b9e2bc, licenza GPL 2. Prima del lancio: estrazione dei `#define` del C.
Alla cieca: 123 rilievi, di cui 89 dal confronto testo-codice (la documentazione nomina file .c che non erano
stati caricati) e 34 dal motore di confronto.
Veri o da guardare:
- `ntdddisk.h` definisce GPT_BASIC_DATA_ATTRIBUTE_READ_ONLY, _SHADOW_COPY, _HIDDEN, _NO_DRIVE_LETTER come
  0x10000000…0x80000000 (32 bit); `winioctl.h` li definisce, correttamente, come 0x1000000000000000…
  0x8000000000000000 (bit 60–63 degli attributi di partizione GPT). Chi usa ntdddisk.h ottiene maschere sbagliate.
- API_VERSION_NUMBER: 9 in dbghelp.h, 7 in imagehlp.h.
- HEAP_TAG_SHIFT: 18 in xdk/mmtypes.h, 16 in xdk/winnt_old.h.
Differenze legittime segnalate comunque: valori IP_* di winsock.h (Winsock 1) contro ws2ipdef.h (Winsock 2),
versioni di Direct3D 8 contro 9.
Dopo le correzioni (campi di bit, elenchi di file riassunti, famiglie di costanti riunite): 12 rilievi
nell'estratto dimostrativo.
