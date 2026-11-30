# Banco di prova sugli esempi pubblici

Generato con `bisso banco` (seme 1), BISSO 0.3.0. Campioni piccoli: indicativi, non conclusivi.

## Gara fittizia
### Verificatore: comportamento corretto per operatore e configurazione

| Operatore | Atteso | identico | normalizzato | tollerante | tollerante senza ancore | parafrasi |
|---|---|---|---|---|---|---|
| nessuna | accettata | 100% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) |
| tipografico | accettata | 0% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) |
| refuso | accettata | 0% (n=12) | 0% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) |
| numero | respinta | 100% (n=11) | 100% (n=11) | 100% (n=11) | 0% (n=11) | 100% (n=11) |
| negazione | respinta | 100% (n=12) | 100% (n=12) | 100% (n=12) | 33% (n=12) | 100% (n=12) |
| cancellazione | respinta | 100% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) | 100% (n=12) |

### Rilevatori

| Rilevatore | Prova | Corretti | Totale |
|---|---|---|---|
| rinvii | rinvio a elemento inesistente | 1 | 1 |

## Manoscritto fittizio
### Verificatore: comportamento corretto per operatore e configurazione

| Operatore | Atteso | identico | normalizzato | tollerante | tollerante senza ancore | parafrasi |
|---|---|---|---|---|---|---|
| nessuna | accettata | 100% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) |
| tipografico | accettata | 0% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) |
| refuso | accettata | 0% (n=2) | 0% (n=2) | 100% (n=2) | 100% (n=2) | 50% (n=2) |
| numero | respinta | 100% (n=5) | 100% (n=5) | 100% (n=5) | 0% (n=5) | 100% (n=5) |
| negazione | respinta | 100% (n=5) | 100% (n=5) | 100% (n=5) | 40% (n=5) | 100% (n=5) |
| cancellazione | respinta | 100% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) | 100% (n=5) |

### Rilevatori

| Rilevatore | Prova | Corretti | Totale |
|---|---|---|---|
| statistiche | falso allarme su test coerente | 2 | 2 |
| statistiche | p-value alterato | 2 | 2 |
| rinvii | rinvio a elemento inesistente | 4 | 4 |
