# Protocollo di valutazione

## 1. Banco di prova a mutazioni (automatico)

`bisso banco <caso>` per ogni caso disponibile. Metriche per operatore e configurazione: quota di comportamenti
corretti, con il numero di prove. Da riportare con intervalli di confidenza (Wilson) quando i casi saranno più di due.

## 2. Casi di riferimento (semi-automatico)

Casi già risolti a mano (per esempio un fascicolo interno, non pubblico) diventano verità di riferimento: si misura
quanti rilievi del caso BISSO ritrova con il proponente e quanti ne propone che il verificatore respinge
(proposte inventate). Le soglie dei livelli si tarano qui.

## 3. Studio con utenti

- Disegno: entro soggetti, tre condizioni bilanciate (lettura lineare, assistente LLM senza verifica, BISSO).
- Materiali: documenti con errori iniettati di tipo noto (stessi operatori del banco, più contraddizioni).
- Metriche: precisione e richiamo degli errori segnalati, tempo, falsi allarmi, accordo tra valutatori (kappa di
  Cohen), carico di lavoro (NASA-TLX), usabilità (SUS).
- Analisi: modelli a effetti misti con partecipante e documento come effetti casuali.
