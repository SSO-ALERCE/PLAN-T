"""Revisión manual de la confiabilidad A/B/C del catálogo (sección 9 del requerimiento).

Flujo:
1. `python -m sevt_engine.catalog_review planilla --catalog catalog.xlsx --out revision.xlsx`
   genera una planilla LOCAL con los eventos del retroanálisis. La planilla tiene datos del catálogo, que no declara
   licencia, así que no se versiona.
2. Una persona abre cada enlace y completa las columnas de revisión.
3. `python -m sevt_engine.catalog_review importar --planilla revision.xlsx` escribe
   `docs/validation/catalog_review.csv`, que sí se versiona. Ese archivo solo tiene el UID, el juicio del revisor
   con sus palabras, la URL que comprobó, la fecha y el nombre o alias del revisor; no copia contenido del catálogo.
4. `catalog.load()` aplica las revisiones: reemplazan la clasificación automática, y "R" (rechazado) excluye el
   evento indicando el motivo.
"""
from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

REVIEW_CSV = Path(__file__).resolve().parents[2] / "docs" / "validation" / "catalog_review.csv"
FIELDS = ["uid", "confiabilidad", "tipo", "hora_utc_corregida", "url_verificada", "fecha_revision", "revisor", "motivo"]
GRADES = {"A", "B", "C", "R"}
# Marca de las filas propuestas por el asistente: no cuentan como revisión manual hasta que una persona las valide
# y ponga su propio nombre o alias en `revisor`.
PROPOSAL_MARK = "PROPUESTA-asistente"
KINDS = {"", "tornado", "tromba", "tromba_a_tierra", "rafaga_descendente", "convectiva_generica"}

CRITERIA = [
    ("A", "Documento oficial (DMC, SENAPRED u organismo público) o publicación científica que describe ESTE evento "
          "(fecha y lugar coinciden). El enlace responde."),
    ("B", "Prensa con evidencia verificable (fotos/video del embudo o daños compatibles) o video original que "
          "muestra el fenómeno; fecha y lugar coherentes con el registro. El enlace responde."),
    ("C", "Solo testimonio, enlace caído, o evidencia que no permite distinguir tornado/tromba de ráfaga "
          "descendente u otra convección."),
    ("R", "Rechazado: la evidencia contradice el registro (otra fecha u otro lugar, fenómeno distinto o montaje). "
          "Se excluye del retroanálisis."),
]


def parse_date(text: str) -> date:
    """Acepta día-mes-año (21-12-2026 o 21/12/2026, como se escribe en Chile) o AAAA-MM-DD."""
    t = text.strip().replace("/", "-")
    if m := re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", t):
        return date(int(m[3]), int(m[2]), int(m[1]))
    return date.fromisoformat(t)


def parse_utc(text: str) -> datetime:
    """Fecha y hora UTC: '21-12-2026 14:30' (día-mes-año) o '2026-12-21 14:30'."""
    t = text.strip().replace("Z", "").replace("T", " ")
    day, _, hm = t.partition(" ")
    d = parse_date(day)
    hh, mm = (int(x) for x in (hm or "00:00").split(":")[:2])
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=UTC)


@dataclass(frozen=True)
class Review:
    uid: str
    grade: str
    kind: str
    time_utc: datetime | None   # corrección de fecha/hora respaldada por url_verificada; None = la del catálogo
    url: str
    reviewed: str
    reviewer: str
    reason: str


def validate(row: dict) -> Review:
    uid = (row.get("uid") or "").strip()
    grade = (row.get("confiabilidad") or "").strip().upper()
    kind = (row.get("tipo") or "").strip()
    url = (row.get("url_verificada") or "").strip()
    raw_t = (row.get("hora_utc_corregida") or "").strip()
    reviewed = (row.get("fecha_revision") or "").strip()
    reviewer = (row.get("revisor") or "").strip()
    reason = (row.get("motivo") or "").strip()
    if not re.fullmatch(r"CL\d{4}", uid):
        raise ValueError(f"UID inválido: {uid!r}")
    if grade not in GRADES:
        raise ValueError(f"{uid}: confiabilidad debe ser A, B, C o R (no {grade!r})")
    if kind not in KINDS:
        raise ValueError(f"{uid}: tipo {kind!r} no reconocido ({', '.join(sorted(KINDS - {''}))})")
    time_utc = None
    if raw_t:
        try:
            time_utc = parse_utc(raw_t)
        except ValueError:
            raise ValueError(f"{uid}: hora_utc_corregida debe ser DD-MM-AAAA HH:MM en UTC (no {raw_t!r})") from None
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"{uid}: corregir la hora exige la URL pública que la respalda")
    if grade in {"A", "B"} and not url.startswith(("http://", "https://")):
        raise ValueError(f"{uid}: A/B exige la URL pública comprobada (regla 1.1)")
    try:
        reviewed = parse_date(reviewed).isoformat()  # se guarda en ISO (AAAA-MM-DD) en el CSV
    except ValueError:
        raise ValueError(f"{uid}: fecha_revision debe ser DD-MM-AAAA (no {reviewed!r})") from None
    if not reviewer:
        raise ValueError(f"{uid}: falta el revisor")
    if reviewer.lower().startswith(PROPOSAL_MARK.lower()):
        raise ValueError(f"{uid}: es una propuesta del asistente; una persona debe validarla y poner su nombre o alias")
    if not reason:
        raise ValueError(f"{uid}: falta el motivo")
    return Review(uid, grade, kind, time_utc, url, reviewed, reviewer, reason)


def load_reviews(path: Path = REVIEW_CSV) -> dict[str, Review]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as f:
        rows = [validate(r) for r in csv.DictReader(f)]
    seen: dict[str, Review] = {}
    for r in rows:
        if r.uid in seen:
            raise ValueError(f"{r.uid}: revisión duplicada en {path.name}")
        seen[r.uid] = r
    return seen


def write_reviews(reviews: list[Review], path: Path = REVIEW_CSV) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for r in sorted(reviews, key=lambda r: r.uid):
            t = r.time_utc.strftime("%Y-%m-%d %H:%M") if r.time_utc else ""
            w.writerow([r.uid, r.grade, r.kind, t, r.url, r.reviewed, r.reviewer, r.reason])


def make_sheet(catalog_path: Path, out: Path) -> int:
    """Planilla local de trabajo: una fila por evento del retroanálisis, con enlaces y columnas para revisar."""
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill

    from . import catalog

    events, _ = catalog.load(catalog_path, apply_reviews=False)
    raw = {}
    ws_in = openpyxl.load_workbook(catalog_path, data_only=True, read_only=True)["Final_Table"]
    rows = list(ws_in.iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    for r in rows[1:]:
        d = dict(zip(hdr, r, strict=False))
        if d.get("UniqueID"):
            raw[d["UniqueID"]] = d
    existing = load_reviews()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "revision"
    cols = ["uid", "fecha_utc", "lugar", "lat", "lon", "tipo_catalogo", "auto", "enlaces", "comentarios_catalogo",
            *FIELDS[1:]]
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True)
    fill = PatternFill("solid", fgColor="FFF2CC")
    for e in sorted(events, key=lambda e: e.time_utc):
        d = raw.get(e.uid, {})
        rv = existing.get(e.uid)
        ws.append([e.uid, e.time_utc.strftime("%d-%m-%Y %H:%M"), d.get("Location") or d.get("Comune") or "",
                   e.lat, e.lon, e.kind, e.reliability, "\n".join(e.urls), d.get("Comments") or "",
                   rv.grade if rv else "", rv.kind if rv else "",
                   rv.time_utc.strftime("%d-%m-%Y %H:%M") if rv and rv.time_utc else "", rv.url if rv else "",
                   parse_date(rv.reviewed).strftime("%d-%m-%Y") if rv else "",
                   rv.reviewer if rv else "", rv.reason if rv else ""])
        for c in ws[ws.max_row][len(cols) - len(FIELDS) + 1:]:
            c.fill = fill
        for c in ws[ws.max_row]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    widths = (8, 16, 22, 8, 8, 14, 6, 60, 40, 13, 18, 17, 40, 14, 14, 50)
    for col, width in zip("ABCDEFGHIJKLMNOP", widths, strict=False):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = "B2"

    crit = wb.create_sheet("criterios")
    crit.append(["confiabilidad", "criterio"])
    for g, txt in CRITERIA:
        crit.append([g, txt])
    crit.append([])
    crit.append(["tipo", "opcional: " + ", ".join(sorted(KINDS - {""})) + " (vacío = sin cambio)"])
    crit.append(["hora_utc_corregida", "opcional, DD-MM-AAAA HH:MM en UTC: solo si una fuente enlazada da otra fecha u "
                 "hora; indicar en motivo de dónde sale y la conversión desde hora local (America/Santiago)"])
    crit.append(["fecha_revision", "DD-MM-AAAA (día-mes-año)"])
    crit.append(["url_verificada", "obligatoria para A y B: el enlace público que se abrió y respalda el juicio"])
    crit.append(["motivo", "con palabras propias; no copiar texto de la fuente"])
    crit.column_dimensions["A"].width = 16
    crit.column_dimensions["B"].width = 110
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return len(events)


def import_sheet(sheet: Path, path: Path = REVIEW_CSV) -> tuple[int, list[str]]:
    """Lee las filas con confiabilidad completada; las demás quedan pendientes. Valida todo antes de escribir."""
    import openpyxl

    ws = openpyxl.load_workbook(sheet, data_only=True, read_only=True)["revision"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    reviews, errors = [], []
    for raw in rows[1:]:
        d = {}
        for k, v in zip(hdr, raw, strict=False):
            if v is None:
                d[k] = ""
            elif isinstance(v, datetime) and k == "fecha_revision":
                d[k] = v.strftime("%d-%m-%Y")
            elif isinstance(v, datetime):
                d[k] = v.strftime("%d-%m-%Y %H:%M")
            else:
                d[k] = str(v)
        if not d.get("confiabilidad", "").strip():
            continue
        try:
            reviews.append(validate(d))
        except ValueError as exc:
            errors.append(str(exc))
    if errors:
        return 0, errors
    write_reviews(reviews, path)
    return len(reviews), []


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("planilla", help="genera la planilla local de revisión")
    p1.add_argument("--catalog", type=Path, required=True)
    p1.add_argument("--out", type=Path, required=True)
    p2 = sub.add_parser("importar", help="valida la planilla y escribe docs/validation/catalog_review.csv")
    p2.add_argument("--planilla", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "planilla":
        n = make_sheet(a.catalog, a.out)
        print(f"{n} eventos → {a.out} (archivo local: no versionar)")
        return 0
    n, errors = import_sheet(a.planilla)
    if errors:
        print("No se escribió nada. Errores:\n- " + "\n- ".join(errors))
        return 1
    print(f"{n} revisiones → {REVIEW_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
