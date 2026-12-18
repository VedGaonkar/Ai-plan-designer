"""Synthetic data for software tests only, not design criteria."""

from unittest.mock import Mock
from types import SimpleNamespace
import pytest, json
from core.store import Store
from config import ROOT
from staad.controller import analyze, stage, deck
from ai_engine.router import route
from house_design.layout import options


def test_same_tick_revision(monkeypatch, tmp_path):
    import core.store

    monkeypatch.setattr(core.store, "stamp", lambda: "20261218T182548210002Z-ffffffff")
    s = Store(tmp_path)
    for i in range(4):
        version = s.save({"floors": i + 1})
        assert s.latest() == (version, {"floors": i + 1})


def fixture():
    return dict(
        units="m kN",
        nodes=[[1, 0, 0, 0], [2, 0, 1, 0]],
        members=[[1, 1, 2]],
        fixed=[1],
        cases=[[1, [[2, "FY", -1]]]],
        combinations=[],
        materials=[["TEST", 1, 0, 1]],
        sections=[[1, 1, 1, "TEST"]],
        analysis=True,
    )


def test_analysis_mock(tmp_path):
    store = Store(tmp_path)
    p = stage(fixture(), store, lambda s: True)
    m = Mock()
    m.GetSTAADFile.return_value = str(p)
    m.GetBaseUnit.return_value = "Metric"
    m.AnalyzeEx.return_value = 3
    with pytest.raises(PermissionError):
        analyze(m, store, lambda *args: False)
    m.AnalyzeEx.assert_not_called()
    assert analyze(m, store, lambda *args: True) == 3
    assert (p.parent / "before-analysis.bak").read_bytes() == p.read_bytes()
    with pytest.raises(PermissionError):
        analyze(m, store, lambda *args: True)
    m.AnalyzeEx.assert_called_once_with(0, 0, 1)


def test_analysis_external_model_mock(tmp_path):
    m = Mock()
    m.GetSTAADFile.return_value = str(ROOT / "examples/brief.json")
    with pytest.raises(PermissionError):
        analyze(m, Store(tmp_path), lambda *args: True)
    m.AnalyzeEx.assert_not_called()


@pytest.mark.parametrize("field", ["fixed", "sections", "materials", "cases"])
def test_incomplete_analysis(field):
    with pytest.raises(ValueError):
        deck({**fixture(), field: []})


def test_no_stretched_baths():
    plans = options(json.loads((ROOT / "examples/brief.json").read_text()))
    for plan in plans:
        assert plan["metrics"]["spare_m2"] > 0
        assert (
            max(r["d"] for l in plan["levels"] for r in l["rooms"] if r["name"].startswith("Bath"))
            < 3
        )


def test_autocad_mock(tmp_path, monkeypatch):
    import win32com.client
    from autocad.controller import dwg
    from pathlib import Path

    app = Mock()
    app.Version = "25.1"
    doc = app.Documents.Open.return_value
    doc.SaveAs.side_effect = lambda name, fmt: Path(name).write_bytes(b"mock")
    monkeypatch.setattr(win32com.client, "GetActiveObject", lambda id: app)
    p = tmp_path / "test.dxf"
    p.write_bytes(b"source")
    dest = dwg(p, True)
    assert p.read_bytes() == b"source" and dest.read_bytes() == b"mock"
    assert doc.SaveAs.call_args.args[1] == 64
    doc.Close.assert_called_once_with(False)
