"""Chapter 65 lab: truth maintenance when nothing is revoked but time passes, and what each strategy costs at scale.
Saffron data is fictional; the scaled register in part 2 is synthetic. Run from code/lab-pack:  python labs/ch65_expiry.py"""
import random, time
from datetime import date, timedelta
from pathlib import Path
from rdflib import Graph, Namespace
ROOT = Path(__file__).resolve().parents[1]
SAF = Namespace("https://example.org/saffron#")
G = Graph(); [G.parse(ROOT / "pack" / f) for f in ("saffron-core.ttl", "data.ttl")]
short = lambda u: str(u).split("#")[-1]
certs = [dict(id=short(c), tech=short(G.value(c, SAF.holder)), scope=short(G.value(c, SAF.scope)),
              start=G.value(c, SAF.validFrom).toPython(), end=G.value(c, SAF.validUntil).toPython())
         for c in G.subjects(SAF.holder, None)]
cities = {short(t): [short(x) for x in G.objects(t, SAF.servesCity)] for t in {G.value(c, SAF.holder) for c in G.subjects(SAF.holder, None)}}

def derive(certs, cities, on):
    """Forward chaining: (tech, city, scope) with its justification and, in the windowed variant, the window it holds for."""
    out = {}
    for c in certs:
        if c["start"] <= on <= c["end"]:
            for city in cities[c["tech"]]:
                out[(c["tech"], city, c["scope"])] = dict(support={c["id"], f"servesCity:{c['tech']}:{city}"}, until=c["end"])
    return out
LOAD = date(2026, 10, 15)
cache = derive(certs, cities, LOAD)
print(f"1. Conclusions materialised on {LOAD}: {len(cache)}")
for k, v in sorted(cache.items()): print(f"   {k}  support={sorted(v['support'])}  until={v['until']}")
for today in (date(2026, 11, 1), date(2026, 11, 2), date(2026, 12, 3)):
    truth = derive(certs, cities, today)
    b = {k for k in cache}                                            # B: justifications, but no clock: nothing was retracted
    bw = {k for k, v in cache.items() if today <= v["until"]}         # B+: justifications that carry the support's window
    stale = sorted(b - set(truth)); stale_w = sorted(bw - set(truth))
    print(f"\n   asked on {today}: truth {len(truth)}; B (justifications, no clock) holds {len(b)}, stale {stale or 'none'}; "
          f"B+ (windowed) holds {len(bw)}, stale {stale_w or 'none'}")

print("\n2. Cost at scale (synthetic register; times on this box)")
random.seed(7)
for n in (100, 1000, 10000):
    sc = [dict(id=f"C{i}", tech=f"t{i}", scope=random.choice(["GasIntervention", "RefrigerantHandling"]),
               start=date(2025, 1, 1) + timedelta(days=random.randint(0, 500)), end=date(2026, 6, 1) + timedelta(days=random.randint(0, 900)))
          for i in range(n)]
    scit = {f"t{i}": random.sample(["pune", "mumbai", "nashik", "nagpur"], k=random.randint(1, 2)) for i in range(n)}
    t0 = time.perf_counter(); full = derive(sc, scit, date(2026, 11, 28)); t_full = time.perf_counter() - t0
    revoked = "C7"
    t0 = time.perf_counter(); kept = {k: v for k, v in full.items() if revoked not in v["support"]}; t_retract = time.perf_counter() - t0
    t0 = time.perf_counter()
    for _ in range(100):
        q = random.choice(list(full)); any(c["tech"] == q[0] and c["scope"] == q[2] and c["start"] <= date(2026, 11, 28) <= c["end"] and q[1] in scit[c["tech"]] for c in sc)
    t_back = (time.perf_counter() - t0) / 100
    t0 = time.perf_counter(); expired = {k for k, v in full.items() if v["until"] < date(2026, 12, 3)}; t_clock = time.perf_counter() - t0
    print(f"   n={n:>6} certs: conclusions {len(full):>6}; recompute {t_full*1000:8.2f} ms; retract by support {t_retract*1000:7.2f} ms; "
          f"windowed sweep {t_clock*1000:6.2f} ms ({len(expired)} expire by 3 Dec); prove one on demand {t_back*1000:6.3f} ms")
