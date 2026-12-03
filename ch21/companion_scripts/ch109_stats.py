"""Chapter 109 worked example: how much do small evaluation sets prove? Wilson intervals, exact McNemar tests on
paired results taken from this lab pack's own outputs, the rule of three for zero-failure criteria, and the number of
questions a release criterion actually needs.  Run from code/lab-pack:  python labs/ch109_stats.py"""
import re, math

class binom:  # the three binomial functions we need, standard library only
    @staticmethod
    def pmf(k, n, p): return math.comb(n, k) * p ** k * (1 - p) ** (n - k)
    @staticmethod
    def cdf(k, n, p): return sum(binom.pmf(i, n, p) for i in range(0, k + 1))
    @staticmethod
    def sf(k, n, p): return 1 - binom.cdf(k, n, p)       # P(X > k)

def wilson(k, n, z=1.96):
    if n == 0: return (0, 1)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)
def mcnemar_exact(b, c):
    """b = cases only A got right, c = cases only B got right; two-sided exact binomial test on the discordant pairs."""
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * binom.cdf(min(b, c), n, 0.5))
def report(name, a_name, a, b_name, b):
    n = len(a); ka, kb = sum(a), sum(b)
    only_a = sum(1 for x, y in zip(a, b) if x and not y); only_b = sum(1 for x, y in zip(a, b) if y and not x)
    la, ha = wilson(ka, n); lb, hb = wilson(kb, n)
    print(f"{name}  (n = {n})")
    print(f"   {a_name:<14} {ka}/{n} = {ka/n:5.0%}   95% Wilson interval {la:4.0%} to {ha:4.0%}")
    print(f"   {b_name:<14} {kb}/{n} = {kb/n:5.0%}   95% Wilson interval {lb:4.0%} to {hb:4.0%}")
    print(f"   discordant pairs: only {a_name} right {only_a}, only {b_name} right {only_b};  exact McNemar p = {mcnemar_exact(only_a, only_b):.4f}\n")

print("1. Paired comparisons from this lab pack's real outputs\n")
txt = open("outputs/ch101_agent.txt").read()
ung = [l.split()[1] == "PASS" for l in txt.splitlines() if l.strip().startswith("unguarded")]
gua = [l.split()[1] == "PASS" for l in txt.splitlines() if l.strip().startswith("guarded")]
report("Chapter 101: healthcare agent, unguarded vs guarded", "unguarded", ung, "guarded", gua)

blocks = re.findall(r"\[(SB-\d+)\][^\n]*\n\s+vector=(\[[^\]]*\]!?)\s+fulltext=(\[[^\]]*\]!?)\s+hybrid=(\[[^\]]*\]!?)\s+hybrid\+graph=(\[[^\]]*\]!?)", open("outputs/lab10_hybrid.txt").read())
vec_clean = [not v.endswith("!") for _, v, f, h, hg in blocks]; hg_clean = [not hg.endswith("!") for _, v, f, h, hg in blocks]
report("Chapter 97 (Lab 10): top 3 free of a superseded or wrong-model bulletin", "vector", vec_clean, "hybrid+graph", hg_clean)

l4 = re.search(r"linking\s+(\d+)/(\d+)", open("outputs/lab12_v0.4.0.txt").read()); l5 = re.search(r"linking\s+(\d+)/(\d+)", open("outputs/lab12_v0.5.0.txt").read())
n = int(l4.group(2)); a = [True] * int(l4.group(1)) + [False] * (n - int(l4.group(1))); b = [True] * int(l5.group(1)) + [False] * (n - int(l5.group(1)))
report("Chapter 99 (Lab 12): entity linking, ontology 0.4.0 vs 0.5.0 (the two failures were fixed, nothing regressed)", "0.4.0", a, "0.5.0", b)

print("2. Zero-failure criteria: the rule of three (0 failures in n -> 95% upper bound about 3/n)")
for n in (20, 30, 100, 300, 1000):
    exact = 1 - 0.05 ** (1 / n)
    print(f"   0 violations in {n:>4} trials: true rate could still be up to {exact:6.2%} (3/n = {3/n:6.2%})")

print("\n3. Can 40 warranty questions show 'accuracy >= 95%'?")
for k in (40, 39, 38):
    lo, hi = wilson(k, 40); print(f"   {k}/40 correct: 95% interval {lo:5.1%} to {hi:5.1%}")
def n_needed(p0, p1, alpha=0.05, power=0.8):
    """smallest n where a one-sided exact test of H0: p <= p0 has the given power when the true accuracy is p1"""
    for n in range(10, 5000):
        k = int(n * p0)                                     # smallest pass mark with false-pass rate <= alpha
        while binom.sf(k - 1, n, p0) > alpha: k += 1
        if binom.sf(k - 1, n, p1) >= power: return n, k
print("   questions needed to show accuracy is above 90% when it is really 97% (alpha 0.05, power 0.8):", "n = %d, pass if >= %d correct" % n_needed(0.90, 0.97))
print("   ... above 95% when it is really 98%:", "n = %d, pass if >= %d correct" % n_needed(0.95, 0.98))
