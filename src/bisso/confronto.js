// Algoritmi di confronto, gemelli di bisso/confronto.py (stessi punteggi: verificato dai test).
// Usato dalla regia (funzione Rielabora) e da node per i test di parità.
const BISSO_CONFRONTO = (() => {
  const QUOTES = { "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " " };
  function normalizza(t) {
    t = t.normalize("NFKC");
    for (const [a, b] of Object.entries(QUOTES)) t = t.split(a).join(b);
    t = t.replace(/([\p{L}\p{N}_])-\s*\n\s*([\p{L}\p{N}_])/gu, "$1$2").replace(/\s+/g, " ");
    return t.trim().toLowerCase();
  }
  function normalizzato(q, t) {
    const i = t.indexOf(normalizza(q));
    return { punteggio: i >= 0 ? 1 : 0, inizio: i >= 0 ? i : null };
  }
  // Sellers (1980): distanza di modifica semi-globale, inizio e fine liberi nel testo.
  function sellers(q, t) {
    q = normalizza(q);
    const m = q.length, n = t.length;
    if (!m || !n) return { punteggio: 0, inizio: null };
    let prev = new Int32Array(n + 1), cur = new Int32Array(n + 1);
    let ps = new Int32Array(n + 1), cs = new Int32Array(n + 1);
    for (let j = 0; j <= n; j++) ps[j] = j;
    for (let i = 1; i <= m; i++) {
      const qc = q.charCodeAt(i - 1);
      cur[0] = i; cs[0] = 0;
      for (let j = 1; j <= n; j++) {
        const d = prev[j - 1] + (t.charCodeAt(j - 1) === qc ? 0 : 1), u = prev[j] + 1, l = cur[j - 1] + 1;
        if (d <= u && d <= l) { cur[j] = d; cs[j] = ps[j - 1]; }
        else if (u <= l) { cur[j] = u; cs[j] = ps[j]; }
        else { cur[j] = l; cs[j] = cs[j - 1]; }
      }
      [prev, cur] = [cur, prev]; [ps, cs] = [cs, ps];
    }
    let jb = 0;
    for (let j = 1; j <= n; j++) if (prev[j] < prev[jb]) jb = j;
    return { punteggio: Math.max(0, 1 - prev[jb] / m), inizio: ps[jb], fine: jb };
  }
  function shingle(s, k) { const o = new Set(); for (let i = 0; i < Math.max(1, s.length - k + 1); i++) o.add(s.slice(i, i + k)); return o; }
  function jaccard(q, t, k = 5) {
    q = normalizza(q);
    const m = q.length;
    if (m < k || t.length < k) return { punteggio: 0, inizio: null };
    const sq = shingle(q, k), passo = Math.max(1, Math.floor(m / 8));
    let best = 0, bi = null;
    for (let i = 0; i < Math.max(1, t.length - m + 1); i += passo) {
      const sw = shingle(t.slice(i, i + m), k);
      let inter = 0; for (const x of sq) if (sw.has(x)) inter++;
      const j = inter / (sq.size + sw.size - inter);
      if (j > best) { best = j; bi = i; }
    }
    return { punteggio: best, inizio: bi, fine: bi == null ? null : bi + m };
  }
  // Ancore numeriche: ogni numero della citazione deve comparire identico nel tratto trovato (vedi confronto.py).
  const NUM = /\d+(?:[.,]\d+)*/g;
  function ancora(qn, t, inizio, fine, margine = 4) {
    const nq = qn.match(NUM) || [];
    if (!nq.length) return true;
    if (inizio == null) return false;
    const tr = t.slice(Math.max(0, inizio - margine), (fine != null ? fine : inizio + qn.length) + margine);
    const nt = tr.match(NUM) || [], k = nq.length;
    for (let i = 0; i + k <= nt.length; i++) if (nq.every((n, j) => nt[i + j] === n)) return true;
    return false;
  }
  // Vincolo di polarità: le negazioni devono coincidere tra citazione e tratto trovato (vedi confronto.py).
  const NEG = /(?<![\p{L}\p{N}_])(non|nessun[oa]?|mai|senza|né|neppure|nemmeno|not|no|never|without|nor)(?![\p{L}\p{N}_])/gu;
  function polarita(qn, t, inizio, fine, margine = 4) {
    if (inizio == null) return false;
    const tr = t.slice(Math.max(0, inizio - margine), fine != null ? fine : inizio + qn.length);
    const a = qn.match(NEG) || [], b = tr.match(NEG) || [];
    return a.length === b.length && a.every((x, i) => x === b[i]);
  }
  return { normalizza, normalizzato, sellers, jaccard, ancora: (qn, t, i, f) => ancora(qn, t, i, f) && polarita(qn, t, i, f) };
})();
if (typeof module !== "undefined" && require.main === module) {
  const casi = JSON.parse(process.argv[2]);
  console.log(JSON.stringify(casi.map(([q, t]) => ({ sellers: BISSO_CONFRONTO.sellers(q, t).punteggio, jaccard: BISSO_CONFRONTO.jaccard(q, t).punteggio }))));
}
