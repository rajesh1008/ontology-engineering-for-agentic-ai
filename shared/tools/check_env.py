"""Lab 0 smoke test: is every tool the Part VIII labs need installed and working?"""
import importlib, platform, shutil, subprocess, sys
from pathlib import Path

ok = True
def report(name, good, detail=""):
    global ok
    ok &= good
    print(f"[{'OK' if good else 'MISSING'}] {name:<22} {detail}")

report("Python >= 3.10", sys.version_info >= (3, 10), platform.python_version())
for mod in ["rdflib", "pyshacl", "owlrl", "owlready2", "mcp", "pytest", "neo4j",
            "numpy", "fastembed", "rank_bm25", "yaml", "llama_cpp"]:
    try:
        m = importlib.import_module(mod)
        report(mod, True, getattr(m, "__version__", "installed"))
    except ImportError as e:
        report(mod, False, str(e))

java = shutil.which("java")
ver = subprocess.run(["java", "-version"], capture_output=True, text=True).stderr.splitlines()[0] if java else ""
report("Java (for HermiT)", bool(java), ver)

pack = Path(__file__).resolve().parent.parent / "pack"
for f in ["saffron-core.ttl", "data.ttl", "bulletins.ttl", "shapes.ttl", "cqs.yaml"]:
    report(f"pack/{f}", (pack / f).exists())
models = list(Path("models").rglob("*.gguf"))
report("local LLM (GGUF)", bool(models), models[0].name if models else "run tools/get_models.py")

try:
    from neo4j import GraphDatabase
    with GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "saffron-lab-pw")) as drv:
        rec = drv.execute_query("CALL dbms.components() YIELD versions, edition "
                                "RETURN versions[0] AS v, edition").records[0]
        n10s = drv.execute_query("SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'n10s' "
                                 "RETURN count(*) AS n").records[0]["n"]
    report("Neo4j server", True, f"{rec['v']} {rec['edition']}, {n10s} n10s procedures")
except Exception as e:
    report("Neo4j server", False, type(e).__name__)
print("\nAll checks passed." if ok else "\nFix the MISSING lines before starting the labs.")
