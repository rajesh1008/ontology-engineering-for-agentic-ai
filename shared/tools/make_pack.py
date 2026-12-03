"""Build the Saffron lab-pack instance data (fictional, deterministic).
Writes pack/data.ttl and pack/sources/tickets_export.csv. Run: python tools/make_pack.py"""
import csv, random
from datetime import date, timedelta
from pathlib import Path

random.seed(20261128)                      # same seed -> same data on every machine
P = Path(__file__).resolve().parent.parent / "pack"
out = ['@prefix saf: <https://example.org/saffron#> .',
       '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .', '']
def d(x): return f'"{x.isoformat()}"^^xsd:date'
def add(s): out.append(s)

cities = {"pune": "Pune", "nagpur": "Nagpur", "mumbai": "Mumbai", "nashik": "Nashik"}
for k, v in cities.items(): add(f'saf:{k} a saf:City ; saf:name "{v}" .')

models = {  # id: (name, category, serial prefix, work types needed for any repair)
 "FrostLine340": ("FrostLine 340", "Refrigerator", "FL340", ["GeneralRepair"]),
 "FrostLine520": ("FrostLine 520", "Refrigerator", "FL520", ["GeneralRepair"]),
 "AquaWave7":    ("AquaWave 7kg", "WashingMachine", "AW7", ["GeneralRepair"]),
 "AquaWave9":    ("AquaWave 9kg", "WashingMachine", "AW9", ["GeneralRepair"]),
 "BreezeMax15":  ("BreezeMax 1.5T", "AirConditioner", "BM15", ["RefrigerantHandling"]),
 "GH200":        ("FlameLine GH-200", "GasHob", "GH200", ["GasIntervention"]),
 "OvenChef60":   ("OvenChef 60", "Oven", "OC60", ["GeneralRepair"]),
 "DishPro12":    ("DishPro 12", "Dishwasher", "DP12", ["GeneralRepair"]),
}
for k, (n, cat, _, _) in models.items():
    add(f'saf:{k} a saf:ProductModel ; saf:name "{n}" ; saf:hasCategory saf:{cat} .')

faults = {"Refrigerator": ["F12", "F21"], "WashingMachine": ["E04", "E07"], "AirConditioner": ["A15"],
          "GasHob": ["G03", "G09"], "Oven": ["G03"], "Dishwasher": ["D02"]}
parts = {  # id: (part number, name, models, fault it usually fixes)
 "P_CR340": ("P-CR-340", "Compressor start relay", ["FrostLine340", "FrostLine520"], "F12"),
 "P_DH520": ("P-DH-520", "Defrost heater", ["FrostLine520"], "F21"),
 "P_DP07":  ("P-DP-07", "Drain pump", ["AquaWave7", "AquaWave9"], "E04"),
 "P_DL07":  ("P-DL-07", "Door lock assembly", ["AquaWave7", "AquaWave9"], "E07"),
 "P_IG200": ("P-IG-200", "Spark igniter", ["GH200"], "G03"),
 "P_TC200": ("P-TC-200", "Burner thermocouple", ["GH200"], "G09"),
 "P_DF12":  ("P-DF-12", "Drying fan", ["DishPro12"], "D02"),
 "P_RG15":  ("P-RG-15", "Refrigerant recharge kit", ["BreezeMax15"], "A15"),
}
for k, (pn, n, ms, _) in parts.items():
    add(f'saf:{k} a saf:Part ; saf:partNumber "{pn}" ; saf:name "{n}" ; '
        + "saf:fitsModel " + " , ".join(f"saf:{m}" for m in ms) + " .")

techs = {  # id: (name, city, models)
 "tech_ravi":  ("Ravi Deshmukh", "pune", ["FrostLine340"]),
 "tech_meera": ("Meera Joshi", "pune", ["AquaWave7", "FrostLine340", "GH200"]),
 "tech_sunil": ("Sunil Patil", "nagpur", ["BreezeMax15"]),
 "tech_dev":   ("Dev Malhotra", "pune", ["GH200", "OvenChef60"]),
 "tech_farah": ("Farah Shaikh", "mumbai", ["GH200", "OvenChef60", "DishPro12"]),
 "tech_imran": ("Imran Qureshi", "mumbai", ["FrostLine340", "FrostLine520", "BreezeMax15"]),
 "tech_kiran": ("Kiran Pawar", "nashik", ["AquaWave7", "AquaWave9", "DishPro12"]),
 "tech_leela": ("Leela Nair", "nagpur", ["FrostLine520", "AquaWave9"]),
 "tech_nikhil": ("Nikhil Gupta", "mumbai", ["AquaWave7", "AquaWave9"]),
 "tech_tara":  ("Tara Kulkarni", "nashik", ["GH200", "FrostLine340"]),
}
for k, (n, c, ms) in techs.items():
    add(f'saf:{k} a saf:Technician ; saf:name "{n}" ; saf:servesCity saf:{c} ; saf:certifiedFor '
        + " , ".join(f"saf:{m}" for m in ms) + " .")

certs = [  # id, holder, scope, from, until, issuer
 ("C-88", "tech_dev", "GasIntervention", date(2024, 11, 1), date(2026, 11, 1)),
 ("C-91", "tech_meera", "GasIntervention", date(2025, 6, 1), date(2027, 5, 31)),
 ("C-40", "tech_sunil", "RefrigerantHandling", date(2025, 1, 1), date(2027, 12, 31)),
 ("C-52", "tech_imran", "RefrigerantHandling", date(2024, 3, 1), date(2026, 2, 28)),
 ("C-77", "tech_farah", "GasIntervention", date(2026, 1, 15), date(2028, 1, 14)),
 ("C-63", "tech_tara", "GasIntervention", date(2025, 9, 1), date(2027, 8, 31)),
]
for cid, h, s, f, u in certs:
    issuer = "Gas Safety Register (fictional)" if s == "GasIntervention" else "Refrigerant Handling Board (fictional)"
    add(f'saf:cert_{cid.replace("-", "")} a saf:Certification ; saf:name "{cid}" ; saf:holder saf:{h} ; '
        f'saf:scope saf:{s} ; saf:validFrom {d(f)} ; saf:validUntil {d(u)} ; saf:issuer "{issuer}" .')

# --- Named core cast (as used in earlier chapters) ---
add('saf:cust_anita saf:name "Anita Kulkarni" ; saf:livesIn saf:pune ; saf:owns saf:unit_FL_2291 , saf:unit_AW_0817 .')
add('saf:cust_vikram a saf:Customer ; saf:name "Vikram Rao" ; saf:livesIn saf:nagpur ; saf:owns saf:unit_BM_5530 .')
add('saf:cust_asha a saf:Customer ; saf:name "Asha Menon" ; saf:livesIn saf:pune ; saf:owns saf:unit_SN_441 .')
core_units = [
 ("unit_FL_2291", "FL340-2291", "FrostLine340", date(2025, 3, 10), [("w_2291", "Warranty", "Standard", date(2025, 3, 10), date(2027, 3, 9), ["GeneralRepair"])]),
 ("unit_AW_0817", "AW7-0817", "AquaWave7", date(2023, 8, 2), [("w_0817", "Warranty", "Standard", date(2023, 8, 2), date(2025, 8, 1), ["GeneralRepair"])]),
 ("unit_BM_5530", "BM15-5530", "BreezeMax15", date(2026, 5, 21), [("w_5530", "Warranty", "Standard", date(2026, 5, 21), date(2027, 5, 20), ["GeneralRepair", "RefrigerantHandling"]),
                                                                   ("xw_5530", "ExtendedWarranty", "Extended", date(2027, 5, 21), date(2030, 5, 20), ["GeneralRepair"])]),
 ("unit_SN_441", "SN-441", "GH200", date(2025, 12, 4), [("w_19", "Warranty", "Gold", date(2025, 12, 4), date(2028, 12, 3), ["GeneralRepair", "GasIntervention"])]),
]
def unit(uid, sn, m, pd, ws):
    add(f'saf:{uid} a saf:Appliance ; saf:serialNumber "{sn}" ; saf:ofModel saf:{m} ; saf:purchaseDate {d(pd)} ; '
        + "saf:coveredBy " + " , ".join(f"saf:{w[0]}" for w in ws) + " .")
    for wid, cls, plan, f, u, wt in ws:
        add(f'saf:{wid} a saf:{cls} ; saf:plan "{plan}" ; saf:validFrom {d(f)} ; saf:validUntil {d(u)} ; saf:coversWorkType '
            + " , ".join(f"saf:{x}" for x in wt) + " .")
for u in core_units: unit(*u)

first = ["Aarav", "Bhavna", "Chetan", "Deepa", "Eshan", "Gauri", "Harsh", "Isha", "Jatin", "Kavya",
         "Lalit", "Mira", "Naveen", "Ojas", "Pooja", "Rahul", "Sana", "Tanvi", "Uday", "Varsha"]
last = ["Bhosale", "Iyer", "Jadhav", "Kapoor", "Mehta", "Pillai", "Rane", "Sawant", "Thakur", "Verma"]
units, owners = [], {}
for i, fn in enumerate(first):
    cid = f"cust_{fn.lower()}"
    city = random.choice(list(cities))
    n_units = 1 + (i % 3 == 0)
    mine = []
    for _ in range(n_units):
        m = random.choice(list(models))
        sn_no = random.randint(1000, 9999)
        uid = f"unit_{models[m][2]}_{sn_no}"
        pd = date(2022, 1, 1) + timedelta(days=random.randint(0, 1700))
        plan = random.choice(["Standard", "Standard", "Gold"])
        wt = ["GeneralRepair"] + (models[m][3] if plan == "Gold" else [])
        wt = sorted(set(wt))
        ws = [(f"w_{sn_no}", "Warranty", plan, pd, pd + timedelta(days=730 if plan == "Standard" else 1095), wt)]
        unit(uid, f"{models[m][2]}-{sn_no}", m, pd, ws)
        mine.append(uid); units.append((uid, m, cid, city)); owners[uid] = cid
    add(f'saf:{cid} a saf:Customer ; saf:name "{fn} {random.choice(last)}" ; saf:livesIn saf:{city} ; saf:owns '
        + " , ".join(f"saf:{u}" for u in mine) + " .")

# --- Tickets: three named ones, then generated history ---
add('saf:ticket_101 a saf:ServiceTicket ; saf:raisedBy saf:cust_anita ; saf:concerns saf:unit_FL_2291 ; saf:hasFault saf:F12 ; '
    'saf:requiresWorkType saf:GeneralRepair ; saf:status "open" ; saf:openedOn "2026-11-25"^^xsd:date .')
add('saf:ticket_102 a saf:ServiceTicket ; saf:raisedBy saf:cust_anita ; saf:concerns saf:unit_AW_0817 ; saf:hasFault saf:E04 ; '
    'saf:requiresWorkType saf:GeneralRepair ; saf:status "open" ; saf:openedOn "2026-11-27"^^xsd:date .')
add('saf:ticket_103 a saf:ServiceTicket ; saf:raisedBy saf:cust_asha ; saf:concerns saf:unit_SN_441 ; saf:hasFault saf:G03 ; '
    'saf:requiresWorkType saf:GasIntervention ; saf:status "open" ; saf:openedOn "2026-11-28"^^xsd:date .')
rows = []
fault_part = {v[3]: k for k, v in parts.items()}
for t in range(104, 144):
    uid, m, cid, city = random.choice(units)
    cat = models[m][1]
    f = random.choice(faults[cat])
    opened = date(2026, 1, 5) + timedelta(days=random.randint(0, 320))
    status = random.choice(["resolved", "resolved", "resolved", "open", "scheduled", "cancelled"])
    wt = models[m][3][0]
    add(f'saf:ticket_{t} a saf:ServiceTicket ; saf:raisedBy saf:{cid} ; saf:concerns saf:{uid} ; saf:hasFault saf:{f} ; '
        f'saf:requiresWorkType saf:{wt} ; saf:status "{status}" ; saf:openedOn {d(opened)} .')
    rows.append([f"T-{t}", cid, models[m][2] + "-" + uid.split("_")[-1], f, status, opened.isoformat()])
    if status in ("resolved", "scheduled"):
        cands = [k for k, (_, c, ms) in techs.items() if c == city and m in ms]
        if cands:
            tech = random.choice(cands)
            vd = opened + timedelta(days=random.randint(1, 6))
            part = fault_part.get(f) if status == "resolved" and random.random() < 0.7 else None
            if part and m not in parts[part][2]: part = None
            add(f'saf:visit_{t} a saf:ServiceVisit ; saf:attends saf:ticket_{t} ; saf:assignedTo saf:{tech} ; saf:visitDate {d(vd)}'
                + (f" ; saf:replacedPart saf:{part}" if part else "") + " .")
(P / "data.ttl").write_text("\n".join(out) + "\n", encoding="utf-8")
with open(P / "sources" / "tickets_export.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["ticket", "customer", "serial", "fault", "status", "opened"]); w.writerows(rows)
print("wrote", len(out) - 3, "statements to pack/data.ttl and", len(rows), "rows to tickets_export.csv")
