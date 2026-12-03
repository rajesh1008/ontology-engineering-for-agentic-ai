"""Chapter 76: Krisnadhi and Hitzler's chess method, run on two real 19th-century games (labs/ch76/games.pgn).
Builds (a) a 'file dump' graph that copies PGN fields, and (b) a pattern-based graph: game as Event, colours as
Agent Roles, half-moves as a Sequence, opening and result as stubs. Asks the same questions of both, then checks
the pattern's axioms with SHACL.  Move legality of the PGN was checked separately with python-chess.
Run from code/lab-pack:  python labs/ch76_chess.py"""
import re
from rdflib import Graph, Namespace, Literal, RDF, XSD
from pyshacl import validate
C = Namespace("https://example.org/chess#"); D = Namespace("https://example.org/pgn#")

def read_pgn(path):
    games = []
    for block in re.split(r"\n(?=\[Event )", open(path).read().strip()):
        tags = dict(re.findall(r'\[(\w+) "([^"]*)"\]', block))
        movetext = " ".join(l for l in block.splitlines() if l and not l.startswith("["))
        sans = [t for t in movetext.split() if not re.match(r"^\d+\.$|^1-0$|^0-1$|^1/2-1/2$", t)]
        games.append((tags, movetext, sans))
    return games

games = read_pgn("labs/ch76/games.pgn")
slug = lambda s: re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
dump, pat = Graph(), Graph()
for i, (tags, movetext, sans) in enumerate(games, 1):
    g = D[f"game{i}"]                                # (a) the file dump: one node, PGN tags as strings
    for k, v in tags.items(): dump.add((g, D[k], Literal(v)))
    dump.add((g, D.movetext, Literal(movetext)))
    G = C[f"game{i}"]                                # (b) the pattern-based model
    pat.add((G, RDF.type, C.Game)); pat.add((G, C.atPlace, C[slug(tags["Site"])]))
    pat.add((G, C.hasOpening, C["eco_" + tags["ECO"]])); pat.add((C["eco_" + tags["ECO"]], RDF.type, C.Opening))
    pat.add((C["eco_" + tags["ECO"]], C.ecoCode, Literal(tags["ECO"])))
    pat.add((G, C.hasResult, C["result_" + slug(tags["Result"])]))
    for colour in ("White", "Black"):
        role = C[f"game{i}_{colour.lower()}"]
        pat.add((G, C.providesRole, role)); pat.add((role, RDF.type, C[colour + "Role"]))
        for person in tags[colour].split(" / "):      # PGN has one string; the world sometimes has two people
            pat.add((role, C.performedBy, C[slug(person)])); pat.add((C[slug(person)], RDF.type, C.Agent))
            pat.add((C[slug(person)], C.name, Literal(person)))
    prev = None
    for n, san in enumerate(sans, 1):
        h = C[f"game{i}_h{n}"]
        pat.add((h, RDF.type, C.HalfMove)); pat.add((G, C.hasHalfMove, h)); pat.add((h, C.san, Literal(san)))
        pat.add((h, C.ply, Literal(n, datatype=XSD.integer)))
        pat.add((h, C.byRole, C[f"game{i}_{'white' if n % 2 else 'black'}"]))
        pat.add((G, C.hasFirstHalfMove, h)) if n == 1 else pat.add((prev, C.nextHalfMove, h))
        prev = h
    pat.add((G, C.hasLastHalfMove, prev))
print(f"dump graph: {len(dump)} triples; pattern graph: {len(pat)} triples; half-moves: {[len(s) for _, _, s in games]}\n")

P = "PREFIX c: <https://example.org/chess#> PREFIX d: <https://example.org/pgn#> "
CQS = [
 ("Who played whom, with which colour?",
  "SELECT ?w ?b WHERE { ?g d:White ?w ; d:Black ?b }",
  "SELECT ?g (GROUP_CONCAT(?wn; separator=' & ') AS ?w) ?b WHERE { { SELECT ?g (GROUP_CONCAT(?bn; separator=' & ') AS ?b) WHERE { ?g c:providesRole [ a c:BlackRole ; c:performedBy/c:name ?bn ] } GROUP BY ?g } ?g c:providesRole [ a c:WhiteRole ; c:performedBy/c:name ?wn ] } GROUP BY ?g ?b"),
 ("What was Black's first move in the C41 game?",
  "SELECT ?mt WHERE { ?g d:ECO 'C41' ; d:movetext ?mt }",
  "SELECT ?san WHERE { ?g c:hasOpening/c:ecoCode 'C41' ; c:hasFirstHalfMove/c:nextHalfMove ?h . ?h c:san ?san }"),
 ("Which half-moves captured and gave check?",
  None,
  "SELECT ?g ?ply ?san WHERE { ?g c:hasHalfMove ?h . ?h c:san ?san ; c:ply ?ply FILTER(CONTAINS(?san,'x') && CONTAINS(?san,'+')) } ORDER BY ?g ?ply"),
 ("Which games did Count Isouard play, and with which colour?",
  "SELECT ?g WHERE { ?g d:Black|d:White ?p FILTER(?p = 'Count Isouard') }",
  "SELECT ?g ?colour WHERE { ?g c:providesRole ?r . ?r c:performedBy/c:name 'Count Isouard' ; a ?colour }"),
 ("What nationality was White in the C33 game?  (outside PGN: a hook, not a deliverable)",
  None,
  "SELECT ?nat WHERE { ?g c:hasOpening/c:ecoCode 'C33' ; c:providesRole [ a c:WhiteRole ; c:performedBy ?p ] . ?p c:nationality ?nat }"),
]
from rdflib import URIRef
loc = lambda x: str(x).split("#")[-1] if isinstance(x, URIRef) else str(x)
for q, qd, qp in CQS:
    print("CQ:", q)
    if qd: print("  dump    :", [tuple(loc(v)[:48] + ('...' if len(loc(v)) > 48 else '') for v in r) for r in dump.query(P + qd)])
    else:  print("  dump    : (no query possible without parsing the movetext string)")
    print("  pattern :", [tuple(loc(v) for v in r) for r in pat.query(P + qp)])

SHAPES = """@prefix sh: <http://www.w3.org/ns/shacl#> . @prefix c: <https://example.org/chess#> .
c:RoleShape a sh:NodeShape ; sh:targetObjectsOf c:providesRole ;
  sh:property [ sh:path c:performedBy ; sh:minCount 1 ; sh:maxCount 1 ; sh:message "A role is performed by exactly one agent." ] .
c:GameShape a sh:NodeShape ; sh:targetClass c:Game ;
  sh:property [ sh:path c:hasFirstHalfMove ; sh:minCount 1 ; sh:maxCount 1 ] ;
  sh:property [ sh:path c:hasLastHalfMove ; sh:minCount 1 ; sh:maxCount 1 ] .
c:HalfMoveShape a sh:NodeShape ; sh:targetClass c:HalfMove ;
  sh:property [ sh:path c:nextHalfMove ; sh:maxCount 1 ] ;
  sh:sparql [ sh:message "A half-move must not be its own successor (directly or indirectly)." ;
    sh:select "PREFIX c: <https://example.org/chess#> SELECT $this WHERE { $this c:nextHalfMove+ $this }" ] ;
  sh:sparql [ sh:message "Consecutive half-moves must alternate colours." ;
    sh:select "PREFIX c: <https://example.org/chess#> SELECT $this WHERE { $this c:nextHalfMove ?n ; c:byRole/a ?t . ?n c:byRole/a ?t }" ] ."""
ok, rg, text = validate(pat, shacl_graph=Graph().parse(data=SHAPES, format="turtle"))
print("\nSHACL on the pattern graph:", "conforms" if ok else "does not conform")
SH = Namespace("http://www.w3.org/ns/shacl#")
for r in rg.subjects(RDF.type, SH.ValidationResult):
    print("  ", loc(rg.value(r, SH.focusNode)), "-", rg.value(r, SH.resultMessage))
