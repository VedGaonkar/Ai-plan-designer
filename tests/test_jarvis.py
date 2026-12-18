import json, math
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from config import ROOT
from core.session import Session
from core.store import write_new
from house_design.brief import metres, validate, missing
from house_design.layout import options, Room, check
from ai_engine.router import route, online
from quantity_estimation.engine import estimate, measure
from staad.controller import snapshot, stage, deck
from autocad.controller import dwg


@pytest.fixture
def brief():
    return json.loads((ROOT / "examples/brief.json").read_text())


@pytest.mark.parametrize("bad", [-1, float("inf"), float("nan"), True, "1 furlong", "1001 m"])
def test_length(bad):
    with pytest.raises(ValueError):
        metres(bad)


def test_units():
    assert metres("35 ft") == metres("10668 mm") == 10.668
    assert metres("12 in") == metres("1 ft")


@pytest.mark.parametrize(
    "edit",
    [
        {"width": 0},
        {"front": 14.04},
        {"left": 10},
        {"right": -1},
        {"height": 0},
        {"floors": 1.1},
        {"bedrooms": True},
        {"living": 1},
        {"shape": "triangle"},
        {"name": "=1+1"},
    ],
)
def test_invalid(brief, edit):
    with pytest.raises(ValueError):
        options({**brief, **edit})


def test_overlap_and_holes():
    with pytest.raises(ValueError, match="overlap"):
        check([Room("X", 0, 0, 2, 2), Room("Y", 1, 1, 2, 2)], 3, 3)
    with pytest.raises(ValueError, match="area"):
        check([Room("X", 0, 0, 2, 2)], 3, 3)
    with pytest.raises(ValueError, match="Invalid"):
        check([Room("X", 0, 0, 0.5, 2)], 3, 3)


def test_floor_and_building_area(brief):
    a, b = options(brief)
    assert a != b
    for p in (a, b):
        m = p["metrics"]
        assert m["plot_m2"] == pytest.approx(35 * 50 * 0.3048**2)
        assert m["envelope_m2"] == pytest.approx(8.668 * 12.24)
        assert m["gross_zones_m2"] == pytest.approx(3 * 8.668 * 12.24)
        rooms = []
        for level in p["levels"]:
            check([Room(**r) for r in level["rooms"]], 8.668, 12.24)
            rooms += level["rooms"]
        assert sum(r["name"].startswith("Bedroom") for r in rooms) == 3
        assert sum(r["name"].startswith("Bathroom") for r in rooms) == 3
        assert m["doors"] + m["windows"] == sum(
            o["kind"] != "Access" for l in p["levels"] for o in l["openings"]
        )


def test_example_command():
    b = route(
        "JARVIS, design a house on my plot measuring 35 ft × 50 ft, with ground plus two floors, three bedrooms, three bathrooms, parking, kitchen, living room, staircase and balcony.",
        {},
    )
    assert b["floors"] == b["bathrooms"] == b["bedrooms"] == 3
    assert "parking" in missing(b) and "front" in missing(b)
    assert route("parking=1; hall=1300 mm", b)["hall"] == 1.3
    assert route("make it four bedrooms", b)["bedrooms"] == 4


@pytest.mark.parametrize(
    "text",
    [
        "",
        "exec=bad",
        "width=10",
        "width=-1 m",
        "overwrite file",
        "floors=2; floors=3",
        "delete bedrooms",
        "approve A",
    ],
)
def test_commands_fail_closed(text):
    with pytest.raises(ValueError):
        route(text, {})


def test_openai_mock():
    client = Mock()

    def call(name, args):
        client.responses.create.return_value.output = [
            SimpleNamespace(type="function_call", name=name, arguments=json.dumps(args))
        ]
        return online("text", {}, client)

    assert call("revise_brief", {"edits": [dict(key="hall", value="4 ft")]}) == {"hall": 1.2192}
    with pytest.raises(ValueError):
        call("delete_file", {})
    with pytest.raises(ValueError):
        call("revise_brief", {"edits": [dict(key="path", value="x")]})


def test_takeoff():
    assert measure("Excavation", [[2, 3, 4], [1, 2, 1]]) == 26
    assert measure("Reinforcement", [[10, 2]]) == 20
    assert measure("Painting", []) is None
    with pytest.raises(ValueError):
        measure("Electrical", [[1.2]])
    with pytest.raises(ValueError):
        measure("RCC", [[2, -3]])
    assert all(row["total"] is None for row in estimate())
    r = dict(material=2, hours=3, wage=4, location="Test", date="2026-01-01", source="Synthetic")
    assert estimate(None, {"Excavation": [[2, 3, 4]]}, {"Excavation": r})[0]["total"] == 336
    with pytest.raises(ValueError):
        estimate(rates={"PCC": {**r, "source": ""}})


def test_session_and_files(tmp_path, brief):
    import ezdxf, openpyxl
    from docx import Document
    from pptx import Presentation

    s = Session(tmp_path)
    s.replace(brief)
    with pytest.raises(PermissionError):
        s.output(0, lambda p: False)
    assert not list(s.store.out.iterdir())
    out = s.output(1, lambda p: True)
    doc = ezdxf.readfile(out / "Concept.dxf")
    assert not doc.audit().errors and doc.units == 6
    assert len(doc.modelspace().query("DIMENSION")) == 6
    assert "J-04" in doc.layouts.names()
    assert json.loads((out / "Concept.jarvis.json").read_text())["units"] == "m"
    wb = openpyxl.load_workbook(out / "BOQ.xlsx")
    assert wb.sheetnames == ["Summary", "Takeoff", "Rates", "BOQ"]
    assert wb["Summary"]["E20"].data_type == "f"
    assert wb["Takeoff"]["D6"].value is None and wb["Takeoff"]["D13"].value > 0
    assert wb["Rates"]["C6"].value is None
    assert Document(out / "Review.docx").tables
    assert len(Presentation(out / "Concept.pptx").slides) == 3
    with pytest.raises(FileExistsError):
        write_new(out / "brief.json", {})
    s2 = Session(tmp_path)
    assert s2.brief == brief and not s2.plans
    s2.command("hall=1.4 m")
    with pytest.raises(ValueError, match="changed"):
        s.output(1, lambda p: True)
    assert json.loads((out / "brief.json").read_text()) == brief
    assert len(list(s.store.logs.glob("*.json"))) == 2


def test_mock_staad():
    m = Mock()
    m.Geometry.GetNodeCount.return_value = 2
    m.Output.AreResultsAvailable.return_value = False
    assert snapshot(m)["nodes"] == 2
    with pytest.raises(ValueError):
        snapshot(m, [1, 2, 3])
    m.Output.AreResultsAvailable.return_value = True
    snapshot(m, [1, 2, 3])
    m.Output.GetMemberEndForces.assert_called_with(2, 1, 3, 0)
    m.Analyze.assert_not_called()


def test_explicit_deck(tmp_path):
    model = dict(
        units="m kN",
        nodes=[[1, 0, 0, 0], [2, 0, 1, 0]],
        members=[[1, 1, 2]],
        fixed=[1],
        cases=[[1, [[2, "FY", -1]]]],
        combinations=[[2, [[1, 1]]]],
    )
    s = Session(tmp_path)
    with pytest.raises(PermissionError):
        stage(model, s.store, lambda _: False)
    path = stage(model, s.store, lambda _: True)
    assert "JOINT LOAD" in path.read_text()
    with pytest.raises(ValueError):
        deck({**model, "fixed": [3]})
    with pytest.raises(ValueError):
        deck({**model, "nodes": [[1, 0, 0, "EXEC"]]})
    with pytest.raises(PermissionError):
        dwg(path)


def test_error_log(tmp_path, brief, monkeypatch):
    s = Session(tmp_path)
    s.replace(brief)
    monkeypatch.setattr("autocad.drawing.draw", Mock(side_effect=RuntimeError("test failure")))
    with pytest.raises(RuntimeError):
        s.output(0, lambda p: True)
    assert "incomplete" in s.store.log.read_text()
    assert not list(s.store.out.rglob("complete.json"))
