"""Chapter 84: describe the lab pack's own code as RDF, then ask impact and coverage questions.
Usage: python labs/ch84_code_graph.py"""
import ast, glob, os, sys, yaml
from rdflib import Graph, Literal, Namespace, RDF, XSD
from pyshacl import validate

SWO, C = Namespace("https://example.org/swo#"), Namespace("https://example.org/code/")
g = Graph().parse("labs/ch84/swo.ttl"); g.bind("swo", SWO); g.bind("c", C)
files = sorted(f for f in glob.glob("labs/*.py") + glob.glob("labs/lab09/*.py") if "ch84" not in f)  # not this script
mods = {os.path.basename(f)[:-3]: f for f in files}

defs, trees = {}, {}
for m, f in mods.items():                     # pass 1: modules and their top-level functions
    trees[m] = tree = ast.parse(open(f).read())
    g.add((C[m], RDF.type, SWO.Module))
    defs[m] = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = C[f"{m}.{n.name}"]; defs[m][n.name] = fn
            is_tool = any(isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "tool" for d in n.decorator_list)
            g.add((fn, RDF.type, SWO.AgentTool if is_tool else SWO.Function))
            g.add((fn, SWO.definedIn, C[m]))
            g.add((fn, SWO.hasDocstring, Literal(ast.get_docstring(n) is not None)))

for m, tree in trees.items():                 # pass 2: imports and calls between our own modules
    alias, names = {}, {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name in mods: alias[a.asname or a.name] = a.name; g.add((C[m], SWO.imports, C[a.name]))
        elif isinstance(n, ast.ImportFrom) and n.module in mods:
            g.add((C[m], SWO.imports, C[n.module]))
            for a in n.names:
                if a.name in defs[n.module]: names[a.asname or a.name] = defs[n.module][a.name]
    for n in tree.body:
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
        for call in (x for x in ast.walk(n) if isinstance(x, ast.Call)):
            f, target = call.func, None
            if isinstance(f, ast.Name): target = names.get(f.id) or defs[m].get(f.id)
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in alias:
                target = defs[alias[f.value.id]].get(f.attr)
            if target is not None: g.add((defs[m][n.name], SWO.calls, target))
    for n in tree.body:                       # code that runs when the module runs, outside any function
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): continue
        for call in (x for x in ast.walk(n) if isinstance(x, ast.Call)):
            f, target = call.func, None
            if isinstance(f, ast.Name): target = names.get(f.id) or defs[m].get(f.id)
            elif isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in alias:
                target = defs[alias[f.value.id]].get(f.attr)
            if target is not None: g.add((C[m], SWO.runsAtTopLevel, target))

CORE_FILE = "saffron-core.ttl"                 # pass 3: where is the ontology file named in the code itself?
for m, tree in trees.items():
    for n in tree.body:
        is_fn = isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        owner = defs[m][n.name] if is_fn else C[m]
        defaults = {id(d) for d in n.args.defaults} if is_fn else set()
        for x in ast.walk(n):
            if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.endswith(CORE_FILE):
                g.add((owner, SWO.defaultsToFile if id(x) in defaults else SWO.namesFile, Literal(x.value)))

# Test cases from the Lab 12 gold set. Entry points recorded from lab12_harness.py, one per layer.
ENTRY = {"linking": ["lab08_graphrag.link"], "answers": ["lab08_graphrag.answer_guarded"],
         "retrieval": ["lab10_hybrid.graph_filter", "lab10_hybrid.rrf", "lab10_hybrid.vector",
                       "lab10_hybrid.fulltext", "lab10_hybrid.wrong_model"]}
gold = yaml.safe_load(open("labs/lab12/gold.yaml"))
for layer, cases in gold.items():
    for c in cases:
        t = C[f"gold/{c['id']}"]; g.add((t, RDF.type, SWO.TestCase)); g.add((t, SWO.layer, Literal(layer)))
        for e in ([f"saffron_mcp.{c['tool']}"] if layer == "tools" else ENTRY.get(layer, [])):
            g.add((t, SWO.exercises, C[e]))

count = lambda cls: len(set(g.subjects(RDF.type, cls)))
print(f"Step 1 - {count(SWO.Module)} modules, {count(SWO.Function) + count(SWO.AgentTool)} functions "
      f"({count(SWO.AgentTool)} agent tools), {len(list(g.triples((None, SWO.calls, None))))} calls, "
      f"{count(SWO.TestCase)} test cases, {len(g)} triples")

PFX = "PREFIX swo: <https://example.org/swo#> PREFIX c: <https://example.org/code/>\n"
def ids(rows): return sorted(str(r[0]).rsplit("/", 1)[-1] for r in rows)

print("\nStep 2 - who imports llm_common (directly)?",
      ids(g.query(PFX + "SELECT ?m WHERE { ?m swo:imports c:llm_common }")))
print("Step 3 - functions that reach llm_common.ask through any chain of calls:")
for r in ids(g.query(PFX + "SELECT DISTINCT ?f WHERE { ?f swo:calls+ c:llm_common.ask }")): print("   ", r)
print("Step 3b - modules whose top-level code reaches llm_common.ask:",
      ids(g.query(PFX + "SELECT DISTINCT ?m WHERE { ?m swo:runsAtTopLevel/swo:calls* c:llm_common.ask }")))
print("Step 4 - gold cases affected if llm_common.ask changes:",
      ids(g.query(PFX + "SELECT DISTINCT ?t WHERE { ?t swo:exercises/swo:calls* c:llm_common.ask }")))
print("         gold cases affected if lab08_graphrag.link changes:",
      ids(g.query(PFX + "SELECT DISTINCT ?t WHERE { ?t swo:exercises/swo:calls* c:lab08_graphrag.link }")))

print("Step 4b - code that names the core ontology file outright (it will ignore --core):")
for r in g.query(PFX + "SELECT ?o ?p WHERE { ?o swo:namesFile ?p } ORDER BY ?o"): print("   ", str(r.o).rsplit("/", 1)[-1])
print("         code that only uses it as a default value:",
      ids(g.query(PFX + "SELECT ?o WHERE { ?o swo:defaultsToFile ?p }")))
print("Step 4c - the same, but only inside the harness and everything it imports:")
for r in g.query(PFX + """SELECT ?o ?p WHERE { c:lab12_harness swo:imports* ?m .
        { ?m swo:namesFile ?p BIND(?m AS ?o) } UNION { ?o swo:definedIn ?m ; swo:namesFile ?p } } ORDER BY ?o"""):
    print("   ", str(r.o).rsplit("/", 1)[-1])

conforms, rg, text = validate(g, shacl_graph=Graph().parse("labs/ch84/policy-shapes.ttl"))
print(f"\nStep 5 - policy check: conforms={conforms}")
for line in text.splitlines():
    if line.strip().startswith(("Focus Node", "Severity", "Message")): print("   ", line.strip())
g.serialize("labs/ch84/code-graph.ttl", format="turtle")
print("\nwrote labs/ch84/code-graph.ttl")
