# Section 2.2 lab: the retrieval gap and compounding reliability (fictional Saffron data)

Run (from this folder):

    python retrieval_gap.py > run_output.txt

Executed on the box 2026-12-01 (IST, UTC+5:30) with Python 3.13.5 and rdflib 7.6.0.
No language model and no embedding model is called. Part A uses a transparent
bag-of-words cosine score as a stand-in for vector similarity; a neural embedding
model would rank differently, but it would still see only the passages, none of
which names ticket 201, its serial or its dates. Part B runs a SPARQL path query
over saffron_policies.ttl. Part C is arithmetic: pass^k = p**k assumes independent
trials of equal difficulty; the unbiased estimator C(c,k)/C(n,k) follows Yao et al.
(2024, tau-bench).
Re-run 2026-12-02 (IST) after the FL340-2290 ticket was renumbered ticket_201 (the Part VIII
domain pack uses ticket_103 for another situation). Output unchanged apart from that id.
