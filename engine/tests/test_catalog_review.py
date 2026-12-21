"""Revisión manual de confiabilidad: validación de filas y aplicación sobre eventos.

No usa el xlsx del catálogo (no se versiona por falta de licencia): prueba la validación y el CSV versionado."""
from pathlib import Path

import pytest

from sevt_engine import catalog_review as cr

OK = {"uid": "CL0098", "confiabilidad": "B", "tipo": "", "hora_utc_corregida": "", "url_verificada": "https://example.org/nota",
      "fecha_revision": "21-12-2026", "revisor": "revisor-1", "motivo": "video coherente con fecha y lugar"}


def test_valid_row():
    r = cr.validate(OK)
    assert (r.uid, r.grade, r.kind) == ("CL0098", "B", "")


@pytest.mark.parametrize("patch, msg", [
    ({"uid": "X1"}, "UID"),
    ({"confiabilidad": "D"}, "A, B, C o R"),
    ({"url_verificada": ""}, "URL"),
    ({"fecha_revision": "12-31-2026"}, "DD-MM-AAAA"),
    ({"revisor": ""}, "revisor"),
    ({"motivo": ""}, "motivo"),
    ({"tipo": "huracan"}, "tipo"),
    ({"revisor": "PROPUESTA-asistente"}, "propuesta"),
    ({"hora_utc_corregida": "ayer"}, "DD-MM-AAAA"),
    ({"hora_utc_corregida": "2021-05-02 22:20", "confiabilidad": "C", "url_verificada": ""}, "URL"),
])
def test_invalid_rows(patch, msg):
    with pytest.raises(ValueError, match=msg):
        cr.validate({**OK, **patch})


def test_c_and_r_do_not_require_url():
    assert cr.validate({**OK, "confiabilidad": "r", "url_verificada": ""}).grade == "R"


def test_roundtrip_and_duplicates(tmp_path: Path):
    p = tmp_path / "rev.csv"
    cr.write_reviews([cr.validate(OK)], p)
    assert cr.load_reviews(p)["CL0098"].reason == OK["motivo"]
    p.write_text(p.read_text() + p.read_text().splitlines()[1] + "\n")
    with pytest.raises(ValueError, match="duplicada"):
        cr.load_reviews(p)


def test_versioned_csv_is_valid():
    """El CSV del repositorio siempre debe cargar sin errores (si alguien lo edita a mano)."""
    cr.load_reviews(cr.REVIEW_CSV)
    assert cr.REVIEW_CSV.read_text(encoding="utf-8").splitlines()[0] == ",".join(cr.FIELDS)


def test_time_correction_roundtrip(tmp_path: Path):
    r = cr.validate({**OK, "hora_utc_corregida": "2021-05-02 22:20"})
    assert r.time_utc.isoformat() == "2021-05-02T22:20:00+00:00"
    p = tmp_path / "rev.csv"
    cr.write_reviews([r], p)
    assert cr.load_reviews(p)["CL0098"].time_utc == r.time_utc


@pytest.mark.parametrize("text", ["21-12-2026", "21/12/2026", "2026-12-21"])
def test_review_date_formats(text):
    assert cr.validate({**OK, "fecha_revision": text}).reviewed == "2026-12-21"


def test_corrected_time_day_first():
    r = cr.validate({**OK, "hora_utc_corregida": "02-05-2021 22:20"})
    assert r.time_utc.isoformat() == "2021-05-02T22:20:00+00:00"
