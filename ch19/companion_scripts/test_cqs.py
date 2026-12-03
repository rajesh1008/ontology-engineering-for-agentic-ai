"""Lab 2, part C: the competency-question registry as a regression test suite.
Run:  pytest -q labs/test_cqs.py            (normal)
      FREEZE=1 pytest -q labs/test_cqs.py   (record answers for entries whose expect is null)"""
import os
from pathlib import Path
import pytest, yaml
from rdflib import Graph

PACK = Path(__file__).resolve().parent.parent / "pack"
DATA = os.environ.get("SAFFRON_DATA", str(PACK / "data.ttl"))
REG = yaml.safe_load((PACK / "cqs.yaml").read_text())
LOCK = PACK / "cqs.lock.yaml"
FROZEN = yaml.safe_load(LOCK.read_text()) if LOCK.exists() else {}

@pytest.fixture(scope="session")
def graph():
    g = Graph()
    for f in [PACK / "saffron-core.ttl", DATA, PACK / "bulletins.ttl"]:
        g.parse(f)
    return g

def answer(graph, cq):
    return sorted(str(r[0]) for r in graph.query(REG["prefix"] + cq["sparql"]))

@pytest.mark.parametrize("cq", REG["cqs"], ids=[c["id"] for c in REG["cqs"]])
def test_cq(graph, cq):
    got = answer(graph, cq)
    expected = cq["expect"] if cq["expect"] is not None else FROZEN.get(cq["id"])
    if expected is None:
        if os.environ.get("FREEZE"):
            FROZEN[cq["id"]] = got
            LOCK.write_text(yaml.safe_dump(FROZEN, sort_keys=True))
            pytest.skip(f"froze {len(got)} answers")
        pytest.fail("no expected answer: run once with FREEZE=1 and review cqs.lock.yaml")
    assert got, f"{cq['id']} returned nothing: '{cq['question']}'"
    assert got == sorted(expected), f"{cq['id']}: {cq['question']}"
