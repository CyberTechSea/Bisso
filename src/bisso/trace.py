"""Traccia degli eventi reali di un'esecuzione: ogni passo del motore lascia una riga JSON.

La regia animata non inventa niente: rigioca questi eventi, con i loro tempi e le loro posizioni.
"""
from __future__ import annotations

import json
import time

_eventi: list[dict] = []
_t0: int | None = None
_ascoltatori: list = []        # funzioni chiamate a ogni evento (console dinamica della GUI)
_muto = False


def ascolta(f):
    """Registra una funzione che riceve ogni evento appena accade; restituisce la funzione per toglierla."""
    _ascoltatori.append(f)
    return lambda: _ascoltatori.remove(f) if f in _ascoltatori else None


def avvia():
    global _t0
    _eventi.clear()
    _t0 = time.perf_counter_ns()


def evento(tipo: str, **dati):
    if _muto or (_t0 is None and not _ascoltatori):
        return
    e = {"t_us": round((time.perf_counter_ns() - (_t0 or time.perf_counter_ns())) / 1000, 1), "tipo": tipo, **dati}
    if _t0 is not None:
        _eventi.append(e)
    for f in list(_ascoltatori):
        try:
            f(e)
        except Exception:
            pass


class cronometro:
    """with cronometro() as c: ...  →  c.us = microsecondi reali."""
    def __enter__(self):
        self._s = time.perf_counter_ns()
        return self

    def __exit__(self, *a):
        self.us = round((time.perf_counter_ns() - self._s) / 1000, 1)


def eventi() -> list[dict]:
    return list(_eventi)


def salva(percorso):
    with open(percorso, "w", encoding="utf-8") as f:
        for e in _eventi:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


class sospeso:
    """with sospeso(): ... — nessun evento registrato (usato dal banco di prova)."""
    def __enter__(self):
        global _t0, _muto
        self._salvato, _t0 = _t0, None
        self._m, _muto = _muto, True

    def __exit__(self, *a):
        global _t0, _muto
        _t0 = self._salvato
        _muto = self._m
