"""Estrazione del testo dai documenti, con pagine e testo normalizzato per i confronti."""
from __future__ import annotations

import re
import shutil
import subprocess
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

_QUOTES = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "}


def normalizza(testo: str) -> str:
    """Testo confrontabile: minuscolo, apostrofi uniformi, spazi compressi."""
    t = unicodedata.normalize("NFKC", testo)
    for a, b in _QUOTES.items():
        t = t.replace(a, b)
    t = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", t)  # parole spezzate a fine riga
    t = re.sub(r"\s+", " ", t)
    return t.strip().lower()


@dataclass
class Documento:
    id: str
    titolo: str
    percorso: Path
    pagine: list[str] = field(default_factory=list)

    @property
    def testo(self) -> str:
        return "\n".join(self.pagine)

    def pagine_norm(self) -> list[str]:
        return [normalizza(p) for p in self.pagine]


def _pdf(path: Path, ocr: bool = True, lingua: str = "ita+eng") -> list[str]:
    """pdftotext (poppler) se disponibile, altrimenti pypdf. Una voce per pagina.

    Le pagine senza testo (scansioni) passano all'OCR con tesseract, se installato: il documento resta
    verificabile, ma il report segnala che quelle pagine vengono da un riconoscimento ottico.
    """
    if shutil.which("pdftotext"):
        out = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
        pagine = out.split("\f")
        pagine = pagine[:-1] if pagine and not pagine[-1].strip() else pagine
    else:
        from pypdf import PdfReader
        pagine = [p.extract_text() or "" for p in PdfReader(str(path)).pages]
    vuote = [i for i, p in enumerate(pagine) if len(p.strip()) < 20]
    if ocr and vuote and shutil.which("tesseract") and shutil.which("pdftoppm"):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for i in vuote:
                base = Path(tmp) / f"p{i + 1}"
                subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-f", str(i + 1), "-l", str(i + 1),
                                "-singlefile", str(path), str(base)], check=True, capture_output=True)
                r = subprocess.run(["tesseract", str(base) + ".png", "-", "-l", lingua], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode == 0 and r.stdout.strip():
                    pagine[i] = r.stdout
                    OCR_PAGINE.setdefault(str(path), []).append(i + 1)
    return pagine


OCR_PAGINE: dict[str, list[int]] = {}   # percorso -> pagine lette con OCR (per il report)


def _docx(path: Path) -> list[str]:
    """Paragrafi e tabelle nell'ordine del documento, letti direttamente da word/document.xml.

    Si usa lxml con huge_tree: i docx con immagini incorporate o tabelle enormi superano i limiti di
    sicurezza predefiniti del parser (errore «Resource limit exceeded»). Un docx non ha pagine stabili:
    le interruzioni di pagina esplicite diventano confini di pagina, altrimenti resta una sola pagina.
    """
    import zipfile
    from lxml import etree
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml")
    radice = etree.fromstring(xml, parser=etree.XMLParser(huge_tree=True, resolve_entities=False, no_network=True))
    body = next(x for x in radice if x.tag.endswith("}body"))
    righe = []
    for blocco in body.iterchildren():
        tag = blocco.tag.rsplit("}", 1)[-1]
        if tag == "p":
            if any(b.tag.endswith("}br") and b.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}type") == "page"
                   for b in blocco.iter()):
                righe.append("\f")
            righe.append("".join(t.text or "" for t in blocco.iter() if t.tag.endswith("}t")))
        elif tag == "tbl":
            for tr in blocco.iter():
                if tr.tag.endswith("}tr"):
                    celle = []
                    for tc in tr:
                        if tc.tag.endswith("}tc"):
                            celle.append(" ".join("".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                                                  for p in tc.iter() if p.tag.endswith("}p")).strip())
                    righe.append("  ".join(celle))
    return [p.strip("\n") for p in "\n".join(righe).split("\f")]


# codice sorgente e configurazioni: si leggono come testo, a blocchi di righe (una «pagina» = 120 righe),
# così le citazioni restano alla lettera e il report indica dove si trovano
LINGUAGGI = {
    ".py": "Python", ".pyw": "Python", ".ipynb": "Jupyter", ".r": "R", ".rmd": "R Markdown", ".qmd": "Quarto",
    ".jl": "Julia", ".m": "MATLAB/Octave", ".js": "JavaScript", ".mjs": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".jsx": "JavaScript", ".java": "Java", ".kt": "Kotlin", ".scala": "Scala", ".c": "C",
    ".h": "C", ".cpp": "C++", ".cc": "C++", ".hpp": "C++", ".cs": "C#", ".go": "Go", ".rs": "Rust", ".rb": "Ruby",
    ".php": "PHP", ".swift": "Swift", ".pl": "Perl", ".lua": "Lua", ".f90": "Fortran", ".f": "Fortran",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell", ".ps1": "PowerShell", ".bat": "Batch", ".sql": "SQL",
    ".gd": "GDScript", ".html": "HTML", ".css": "CSS", ".xml": "XML", ".json": "JSON", ".yaml": "YAML",
    ".yml": "YAML", ".asm": "Assembly", ".s": "Assembly", ".inc": "Assembly (include)", ".bas": "BASIC",
    ".pas": "Pascal", ".for": "Fortran", ".f": "Fortran", ".f90": "Fortran", ".cob": "COBOL", ".cff": "YAML (CITATION.cff)", ".toml": "TOML", ".ini": "INI", ".cfg": "INI", ".tex": "LaTeX", ".bib": "BibTeX",
    ".dockerfile": "Dockerfile", ".mk": "Make",
}
NOMI_CODICE = {"dockerfile": "Dockerfile", "makefile": "Make", "requirements.txt": "requisiti Python",
               "environment.yml": "ambiente conda", "description": "R DESCRIPTION", "cargo.toml": "TOML", "package.json": "JSON"}
RIGHE_PAGINA = 120


def linguaggio(p: Path) -> str | None:
    return NOMI_CODICE.get(p.name.lower()) or LINGUAGGI.get(p.suffix.lower())


def _codice(p: Path) -> list[str]:
    if p.suffix.lower() == ".ipynb":
        import json
        nb = json.loads(p.read_text(encoding="utf-8"))
        righe = []
        for i, c in enumerate(nb.get("cells", []), 1):
            src = c.get("source", "")
            src = "".join(src) if isinstance(src, list) else src
            righe.append(f"# [cella {i} · {c.get('cell_type', '?')}]")
            righe.extend(src.splitlines())
    else:
        righe = leggi_testo(p).splitlines()
    return ["\n".join(righe[i:i + RIGHE_PAGINA]) for i in range(0, max(1, len(righe)), RIGHE_PAGINA)]


def leggi_testo(p: Path) -> str:
    """Testo di un file: UTF-8 se valido, altrimenti la codifica più probabile (cp437 per i file DOS con
    caratteri di cornice, cp1252 per gli altri). Non si ferma mai su un byte inatteso."""
    b = p.read_bytes()
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        cornici = sum(0xB0 <= x <= 0xDF for x in b)
        alti = sum(x >= 0x80 for x in b) or 1
        return b.decode("cp437" if cornici / alti > 0.5 else "cp1252", errors="replace")


def carica(id: str, titolo: str, percorso: str | Path) -> Documento:
    p = Path(percorso)
    if linguaggio(p) and p.suffix.lower() not in (".md", ".txt") or p.name.lower() == "requirements.txt":
        pagine = _codice(p)
    elif p.suffix.lower() == ".pdf":
        pagine = _pdf(p)
    elif p.suffix.lower() == ".docx":
        pagine = _docx(p)
    elif p.suffix.lower() in (".md", ".txt", ".text", ".markdown", ".rst", "") or p.name.upper() in (
            "README", "CHANGES", "CHANGELOG", "AUTHORS", "COPYING", "LICENSE", "INSTALL", "NEWS", "TODO", "CREDITS"):
        # il carattere di avanzamento pagina (\f) separa le pagine anche nei file di testo
        pagine = leggi_testo(p).split("\f")
    else:
        raise ValueError(f"formato non supportato: {p.suffix} (PDF, DOCX, MD, TXT o codice sorgente)")
    return Documento(id=id, titolo=titolo, percorso=p, pagine=pagine)
