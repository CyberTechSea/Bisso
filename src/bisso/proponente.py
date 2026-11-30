"""Proponente: il modello legge i documenti e propone rilievi con citazioni esatte. Non decide nulla:
ogni proposta passa dal verificatore deterministico (verify.py) prima di comparire.

Il testo dei documenti viene inviato all'API: serve il consenso esplicito (--consenti-invio).
Per documenti riservati usare un modello locale con la stessa interfaccia (funzione `proponi`).
"""
from __future__ import annotations

import json
import os

from . import trace
from .modello import TIPI, Rilievo, rilievo_da_dict

SCHEMA = {
    "name": "proponi_rilievi",
    "description": "Restituisce i rilievi trovati nei documenti, ciascuno con citazioni copiate alla lettera.",
    "input_schema": {
        "type": "object",
        "properties": {"rilievi": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "tipo": {"type": "string", "enum": list(TIPI)},
                "gravita": {"type": "string", "enum": ["alta", "media", "bassa"]},
                "titolo": {"type": "string"},
                "spiegazione": {"type": "string"},
                "citazioni": {"type": "array", "items": {"type": "object", "properties": {
                    "doc": {"type": "string"}, "testo": {"type": "string"}}, "required": ["doc", "testo"]}},
                "assenze": {"type": "array", "items": {"type": "object", "properties": {
                    "doc": {"type": "string"}, "termine": {"type": "string"}}, "required": ["doc", "termine"]}},
            },
            "required": ["id", "tipo", "gravita", "titolo", "spiegazione", "citazioni"]}}},
        "required": ["rilievi"]},
}

ISTRUZIONI = """Sei un revisore. Confronta i documenti e trova incoerenze tra documenti, clausole sfavorevoli,
cose che mancano, dipendenze implicite, statistiche e fonti da controllare. Regole:
- ogni citazione è copiata ALLA LETTERA dal documento indicato, refusi compresi, al massimo 25 parole;
- una mancanza si dimostra con "assenze": il termine che NON compare nel documento;
- nessun rilievo senza almeno una citazione o un'assenza; niente conoscenze esterne non marcate.
{modalita}"""

MODALITA = {
    "singolo": "Modalità UN DOCUMENTO: cerca incoerenze interne (numeri, rinvii, definizioni) e affermazioni da verificare su fonti.",
    "multiplo": "Modalità PIÙ DOCUMENTI: cerca soprattutto contraddizioni tra documenti diversi.",
    "revisore": "Modalità REVISORE: elenca affermazioni con citazione bibliografica, statistiche riportate, incoerenze tra abstract, metodi e risultati.",
}


def proponi(docs: dict, modalita="multiplo", modello="claude-sonnet-5-5", consenti_invio=False, max_tokens=16000) -> list[Rilievo]:
    if not consenti_invio:
        raise PermissionError("Il testo dei documenti verrebbe inviato all'API: rilancia con --consenti-invio "
                              "oppure usa un modello locale.")
    import anthropic

    corpo = "\n\n".join(f"<documento id=\"{k}\" titolo=\"{d.titolo}\">\n" +
                        "\n".join(f"[pagina {i}]\n{p}" for i, p in enumerate(d.pagine, 1)) + "\n</documento>"
                        for k, d in docs.items())
    client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    trace.evento("modello_avvio", modello=modello, modalita=modalita, caratteri=len(corpo))
    with trace.cronometro() as cr:
        r = client.messages.create(
            model=modello, max_tokens=max_tokens,
            system=ISTRUZIONI.format(modalita=MODALITA[modalita]),
            tools=[SCHEMA], tool_choice={"type": "tool", "name": "proponi_rilievi"},
            messages=[{"role": "user", "content": corpo}],
        )
    blocco = next(b for b in r.content if b.type == "tool_use")
    grezzi = blocco.input.get("rilievi", [])
    trace.evento("modello_fine", rilievi=len(grezzi), us=cr.us,
                 token_in=getattr(r.usage, "input_tokens", None), token_out=getattr(r.usage, "output_tokens", None))
    return [da_json(x) for x in grezzi]


def da_json(x: dict) -> Rilievo:
    return rilievo_da_dict(x, origine="modello")


def salva_proposte(rilievi, percorso):
    """Le proposte del modello si salvano: rielaborarle non richiede di richiamarlo."""
    with open(percorso, "w", encoding="utf-8") as f:
        json.dump([{"id": r.id, "tipo": r.tipo, "gravita": r.gravita, "titolo": r.titolo,
                    "spiegazione": r.spiegazione, "citazioni": [{"doc": c.doc, "testo": c.testo} for c in r.citazioni],
                    "assenze": [{"doc": a.doc, "termine": a.termine} for a in r.assenze]} for r in rilievi],
                  f, ensure_ascii=False, indent=1)
