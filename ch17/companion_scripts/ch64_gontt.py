"""Chapter 64: NeOn's scheduling decision procedure as code, after Suárez-Figueroa, Gómez-Pérez and Fernández-López,
'Scheduling ontology development projects' (gOntt): yes/no questions select scenarios; the selection restrictions
(4 => 3, 5 => 3, 6 => 5, 1 always) are applied; the most specific waterfall model version is chosen; and, following the
ORSD guidelines, prioritised CQ groups select the iterative-incremental model instead. Saffron increments are fictional.
Run from code/lab-pack:  python labs/ch64_gontt.py"""
QUESTIONS = {  # scenario: (question, waterfall version the paper's decision tree attaches to a 'yes')
    2: ("Will you use any non-ontological resource such as thesauri, data bases, etc.?", "6"),
    3: ("Will you use any ontological resource?", "5"),
    4: ("Will you use and redesign any ontological resource?", "6"),
    5: ("Will you use and merge a set of ontological resources?", "5+merging"),
    6: ("Will you use, merge, and redesign a set of ontological resources?", "6+merging"),
    7: ("Will you use ontology design patterns?", "5"),
    8: ("Will you restructure your ontology network?", "4"),
    9: ("Will you develop your ontology network in different natural languages?", "4")}
PHASES = {"4": {"initiation", "design", "implementation", "maintenance"}}
PHASES["5"] = PHASES["4"] | {"reuse"}; PHASES["5+merging"] = PHASES["5"] | {"merging"}
PHASES["6"] = PHASES["5"] | {"reengineering"}; PHASES["6+merging"] = PHASES["6"] | {"merging"}
def plan(yes, cq_priorities):
    s = {1} | set(yes)                     # scenario 1 is mandatory
    changed = True
    while changed:                          # restrictions from the paper
        before = set(s)
        if 4 in s or 5 in s: s.add(3)
        if 6 in s: s.add(5)
        changed = s != before
    need = set().union(*(PHASES[QUESTIONS[x][1]] for x in s if x in QUESTIONS)) if s - {1} else PHASES["4"]
    version = min((v for v in PHASES if PHASES[v] >= need), key=lambda v: len(PHASES[v]))   # most specific model covering all
    model = "iterative-incremental, each iteration a " if cq_priorities else ""
    return sorted(s), f"{model}{version}-phase waterfall", sorted(need, key=["initiation","reuse","merging","reengineering","design","implementation","maintenance"].index)
INCREMENTS = {
    "fault codes from the service spreadsheet, linked to a reused DUL hook": ([2, 7, 3], False),
    "merge the dealer's appliance taxonomy with ours and redesign it": ([6], True),
    "Hindi and Marathi labels for the desk vocabulary": ([9], True),
    "a brand-new module for refrigerant handling, no resources": ([], False)}
for name, (yes, prio) in INCREMENTS.items():
    sc, model, phases = plan(yes, prio)
    print(f"{name}\n   yes to scenarios {yes or '-'} -> scenarios {sc}\n   model: {model}; phases: {' > '.join(phases)}")
