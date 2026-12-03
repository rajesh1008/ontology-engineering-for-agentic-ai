"""Chapter 63: the SENSUS-based pruning method (Swartout et al. 1997, as described by Gomez-Perez et al. 2004, 3.3.6)
run with schema.org standing in for SENSUS.  Processes: 1 seed terms, 2 link them (labs/ch63/seed-links.tsv),
3 add paths to the root, 4 add new terms and their paths, 5 consider complete subtrees under busy nodes.
Input: /workspace/data-vocabs/schemaorg.ttl (see Chapter 71).  Run from code/lab-pack:  python labs/ch63_sensus.py"""
import csv
from collections import Counter
from rdflib import Graph, Namespace, RDF, RDFS
SDO = Namespace("https://schema.org/")
s = Graph().parse("/workspace/data-vocabs/schemaorg.ttl")
types = {c for c in s.subjects(RDF.type, RDFS.Class) if str(c).startswith(str(SDO))}
sup = {c: set(o for o in s.objects(c, RDFS.subClassOf) if o in types) for c in types}
sub = {c: set() for c in types}
for c, ps in sup.items():
    for p in ps: sub[p].add(c)
short = lambda u: str(u).replace(str(SDO), "")
def paths_up(c):                       # every path from c to the root (schema.org allows several parents)
    if not sup[c]: return [[c]]
    return [[c] + p for parent in sup[c] for p in paths_up(parent)]
def descendants(c):
    out = set()
    for k in sub[c]: out |= {k} | descendants(k)
    return out

rows = [r for r in csv.DictReader((l for l in open("labs/ch63/seed-links.tsv") if not l.startswith("#")), delimiter="\t")]
linked = {r["seed"]: SDO[r["schema_type"]] for r in rows if r["schema_type"]}
print(f"Process 1-2: {len(rows)} seed terms, {len(linked)} linked, unlinked: {[r['seed'] for r in rows if not r['schema_type']]}")
missing = [short(t) for t in linked.values() if t not in types]
print(f"   linked types that do not exist in this schema.org release: {missing}")

def skeleton(targets):
    keep, through = set(), Counter()
    for t in targets:
        for path in paths_up(t):
            keep |= set(path)
            for node in path[1:]: through[node] += 1
    return keep, through
keep, through = skeleton(set(linked.values()))
print(f"Process 3: paths to the root give a skeleton of {len(keep)} of {len(types)} schema.org types:")
print("   " + ", ".join(sorted(short(k) for k in keep)))

new_terms = {"Spare-part supplier": SDO.Organization, "Customer address": SDO.PostalAddress}
keep2, through2 = skeleton(set(linked.values()) | set(new_terms.values()))
print(f"Process 4: adding {list(new_terms)} -> {len(keep2)} types (+{len(keep2 - keep)}: {sorted(short(k) for k in keep2 - keep)})")

print("Process 5: busiest nodes (paths through them) and the size of the subtree you would add:")
for node, n in through2.most_common(8):
    d = descendants(node)
    print(f"   {short(node):18} paths through: {n:2}   subtree: {len(d):4} types   already kept: {len(d & keep2)}")
