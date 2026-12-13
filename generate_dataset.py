"""Generates sample CSV data for the LabTrack database (6 tables)."""
import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

random.seed(2026)
OUT = Path(__file__).parent
TODAY = date(2026, 12, 7)


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow(["" if v is None else v for v in r])
    print(f"{name}: {len(rows)} rows")


def rand_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))


# ---------------- Laboratories ----------------
labs = [
    (1, "CCIS Computer Laboratory 1", "Main Building, South Wing, Room S501"),
    (2, "CCIS Computer Laboratory 2", "Main Building, South Wing, Room S502"),
    (3, "CCIS Computer Laboratory 3", "Main Building, South Wing, Room S503"),
    (4, "CCIS Computer Laboratory 4", "Main Building, South Wing, Room S504"),
    (5, "CCIS Networking Laboratory", "Main Building, South Wing, Room S505"),
    (6, "CCIS Multimedia Laboratory", "Main Building, South Wing, Room S506"),
    (7, "CCIS Software Engineering Laboratory", "Main Building, South Wing, Room S507"),
    (8, "CCIS Research and Innovation Laboratory", "Main Building, South Wing, Room S508"),
]

# ---------------- Categories ----------------
# id, name, asset_type, tag prefix, warranty years, (brand, model, cost range) options
categories = [
    (1, "Desktop Computer", "Computer", "PC", 3, [("Lenovo", "ThinkCentre M70s Gen 3", (38000, 45000)), ("Dell", "OptiPlex 7010 SFF", (40000, 48000)), ("Acer", "Veriton X4690G", (33000, 39000))]),
    (2, "Laptop", "Computer", "LT", 2, [("Lenovo", "ThinkPad E14 Gen 5", (48000, 56000)), ("ASUS", "ExpertBook B1 B1402", (42000, 49000)), ("Acer", "TravelMate P214-54", (39000, 45000))]),
    (3, "All-in-One PC", "Computer", "AIO", 3, [("HP", "ProOne 440 G9", (52000, 60000)), ("Lenovo", "ThinkCentre neo 30a 24", (45000, 52000))]),
    (4, "Monitor", "Peripheral", "MON", 3, [("Dell", "E2223HN 21.5\"", (6200, 7500)), ("Acer", "V227Q 21.5\"", (5200, 6300)), ("Samsung", "LS22C310 22\"", (5500, 6800))]),
    (5, "Keyboard", "Peripheral", "KB", 1, [("Logitech", "K120", (450, 650)), ("A4Tech", "KRS-85", (350, 500)), ("Dell", "KB216", (700, 900))]),
    (6, "Mouse", "Peripheral", "MS", 1, [("Logitech", "B100", (250, 400)), ("A4Tech", "OP-620D", (200, 320)), ("Dell", "MS116", (350, 500))]),
    (7, "Headset", "Peripheral", "HS", 1, [("Logitech", "H340 USB", (1500, 1900)), ("A4Tech", "HS-50", (600, 850))]),
    (8, "Printer", "Peripheral", "PRN", 2, [("Epson", "EcoTank L3250", (9800, 11500)), ("Brother", "HL-L2350DW", (8500, 10200)), ("Canon", "PIXMA G3010", (8900, 10500))]),
    (9, "UPS", "Peripheral", "UPS", 2, [("APC", "BX1000MI-MS", (6200, 7400)), ("Secure", "SUPS-1000", (3800, 4800))]),
    (10, "Projector", "Gadget", "PRJ", 2, [("Epson", "EB-X51", (28000, 33000)), ("BenQ", "MX560", (24000, 29000))]),
    (11, "Tablet", "Gadget", "TAB", 1, [("Samsung", "Galaxy Tab A9+", (13000, 15500)), ("Apple", "iPad 10th Gen", (27000, 31000))]),
    (12, "Network Switch", "Gadget", "NSW", 3, [("TP-Link", "TL-SG1024D 24-Port", (5200, 6500)), ("Cisco", "CBS110-24T", (11500, 13800))]),
]
cat_by_id = {c[0]: c for c in categories}

# ---------------- Suppliers ----------------
suppliers = [
    (1, "Sample Supplier 01", "DEMO-0001"),
    (2, "Sample Supplier 02", "DEMO-0002"),
    (3, "Sample Supplier 03", "DEMO-0003"),
    (4, "Sample Supplier 04", "DEMO-0004"),
    (5, "Sample Supplier 05", "DEMO-0005"),
    (6, "Sample Supplier 06", "DEMO-0006"),
    (7, "Sample Supplier 07", "DEMO-0007"),
    (8, "Sample Supplier 08", "DEMO-0008"),
    (9, "Sample Supplier 09", "DEMO-0009"),
    (10, "Sample Supplier 10", "DEMO-0010"),
]

# ---------------- Assets ----------------
# Per-lab composition (category_id: quantity)
lab_plan = {
    1: {1: 6, 4: 6, 5: 2, 6: 2, 9: 1, 10: 1},
    2: {1: 6, 4: 6, 5: 2, 6: 2, 9: 1, 10: 1},
    3: {1: 6, 4: 6, 5: 2, 6: 2, 9: 1, 10: 1},
    4: {1: 6, 4: 6, 5: 2, 6: 2, 9: 1, 10: 1},
    5: {1: 4, 4: 4, 12: 3, 2: 2, 9: 1, 10: 1},
    6: {3: 5, 7: 5, 11: 3, 8: 1, 10: 1},
    7: {2: 6, 4: 3, 6: 3, 8: 1, 10: 1},
    8: {3: 3, 2: 3, 11: 2, 8: 1, 7: 2, 12: 1},
}

tag_counter = {}
serials = set()
assets = []
asset_id = 0
for lab_id, plan in lab_plan.items():
    for cat_id, qty in plan.items():
        cid, cname, atype, prefix, wyears, options = cat_by_id[cat_id]
        # Assets of the same kind in a lab are usually bought in one batch
        batch_date = rand_date(date(2019, 6, 1), date(2026, 9, 30))
        brand, model, (lo, hi) = random.choice(options)
        supplier = random.choice(suppliers)[0] if random.random() > 0.06 else None
        unit_cost = round(random.uniform(lo, hi) / 50) * 50
        for _ in range(qty):
            asset_id += 1
            tag_counter[prefix] = tag_counter.get(prefix, 0) + 1
            tag = f"CCIS-{prefix}-{tag_counter[prefix]:04d}"
            while True:
                sn = brand[:2].upper() + "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789", k=10))
                if sn not in serials:
                    serials.add(sn)
                    break
            acquired = batch_date + timedelta(days=random.randint(0, 3))
            warranty = date(acquired.year + wyears, acquired.month, min(acquired.day, 28))
            age = (TODAY - acquired).days / 365
            r = random.random()
            if age > 5.5 and r < 0.35:
                cond, status = random.choice(["Poor", "Defective"]), "Retired"
            elif r < 0.07:
                cond, status = "Defective", "Under Repair"
            elif r < 0.11:
                cond, status = "Poor", "Under Repair"
            elif r < 0.13 and cat_id in (5, 6, 7, 11):
                cond, status = "Good", "Missing"
            elif age > 3 and r < 0.40:
                cond, status = "Fair", "Active"
            else:
                cond, status = "Good", "Active"
            assets.append({
                "asset_id": asset_id, "asset_tag": tag, "name": f"{brand} {model} {cname}",
                "brand": brand, "model": model, "serial_no": sn, "category_id": cat_id,
                "lab_id": lab_id, "supplier_id": supplier, "purchase_cost": f"{unit_cost:.2f}",
                "date_acquired": acquired, "warranty_expiry": warranty,
                "condition_status": cond, "status": status,
            })

# ---------------- Issue reports ----------------
faculty = [
    "Faculty Member 01", "Faculty Member 02", "Faculty Member 03",
    "Faculty Member 04", "Faculty Member 05", "Faculty Member 06",
    "Faculty Member 07", "Faculty Member 08", "Faculty Member 09",
    "Faculty Member 10", "Faculty Member 11", "Faculty Member 12",
]
technicians = [
    "Lab Technician 01", "Lab Technician 02", "Lab Technician 03",
    "Lab Technician 04", "Lab Technician 05",
]

# (problem, fix, cost range)
problems = {
    "computer": [
        ("Unit does not boot; stuck on the BIOS screen.", "Replaced CMOS battery and reset BIOS settings.", (150, 300)),
        ("Blue screen error appears during startup.", "Repaired corrupted system files and updated drivers.", (0, 0)),
        ("Very slow performance when opening applications.", "Replaced HDD with 512GB SSD and reinstalled OS.", (2500, 3500)),
        ("No network connection on this unit.", "Replaced faulty LAN cable and reconfigured network adapter.", (150, 350)),
        ("Unit shuts down randomly during class.", "Cleaned internal dust and replaced thermal paste on CPU.", (200, 400)),
        ("Power supply not working; unit will not turn on.", "Replaced defective power supply unit.", (1800, 2800)),
        ("Front USB ports do not detect flash drives.", "Reconnected front panel USB header and updated chipset drivers.", (0, 0)),
    ],
    4: [("No display; monitor shows 'No Signal'.", "Replaced defective VGA/HDMI cable.", (180, 350)),
        ("Screen flickers continuously.", "Replaced monitor power adapter board.", (900, 1500)),
        ("Vertical lines appear on the screen.", "Sent to supplier for panel replacement under warranty.", (0, 0))],
    5: [("Several keys are not working.", "Replaced keyboard with spare unit.", (450, 650)),
        ("Keyboard is not detected by the computer.", "Replaced damaged USB cable.", (150, 250))],
    6: [("Mouse cursor does not move.", "Cleaned optical sensor and replaced mouse pad.", (50, 120)),
        ("Left click does not respond.", "Replaced mouse switch.", (80, 150))],
    7: [("No audio from the left ear cup.", "Resoldered speaker wire.", (100, 200)),
        ("Microphone is not working.", "Replaced headset microphone boom.", (250, 400))],
    8: [("Paper jams on every print job.", "Cleaned and replaced paper pickup roller.", (450, 700)),
        ("Printouts are faded and streaked.", "Cleaned print head and refilled ink.", (300, 600))],
    9: [("Battery does not hold charge during power interruption.", "Replaced UPS battery.", (1400, 1900)),
        ("UPS beeps continuously.", "Recalibrated UPS and replaced faulty battery terminal.", (200, 350))],
    10: [("Projected image is dim with distorted colors.", "Replaced projector lamp.", (3500, 5200)),
         ("Projector does not detect HDMI input.", "Replaced HDMI port module.", (900, 1400))],
    11: [("Battery drains very quickly.", "Replaced tablet battery.", (1800, 2600)),
         ("Touchscreen is unresponsive in some areas.", "Recalibrated touchscreen and updated firmware.", (0, 0))],
    12: [("Several ports are not working.", "Replaced switch with spare unit; defective unit returned to supplier.", (0, 0)),
         ("Intermittent network connection in the lab.", "Re-terminated patch cables and rebooted switch.", (200, 450))],
}


def problem_pool(cat_id):
    return problems["computer"] if cat_id in (1, 2, 3) else problems[cat_id]


def rand_dt(d0, d1):
    d = rand_date(d0, d1)
    return datetime(d.year, d.month, d.day, random.randint(7, 19), random.choice([0, 10, 15, 20, 30, 40, 45, 50]))


issues = []  # dicts
issue_id = 0
# Every asset under repair gets an open or in-progress issue
for a in assets:
    if a["status"] == "Under Repair":
        issue_id += 1
        p = random.choice(problem_pool(a["category_id"]))
        issues.append({"issue_id": issue_id, "asset_id": a["asset_id"], "reported_by": random.choice(faculty),
                       "description": p[0], "date_reported": rand_dt(date(2026, 10, 15), date(2026, 12, 5)),
                       "status": random.choice(["Open", "In Progress"]), "_p": p})
# Past issues that were resolved
eligible = [a for a in assets if a["status"] in ("Active", "Retired") and a["date_acquired"] < date(2026, 8, 1)]
for a in random.sample(eligible, 34):
    issue_id += 1
    p = random.choice(problem_pool(a["category_id"]))
    start = max(a["date_acquired"] + timedelta(days=60), date(2025, 1, 6))
    issues.append({"issue_id": issue_id, "asset_id": a["asset_id"], "reported_by": random.choice(faculty),
                   "description": p[0], "date_reported": rand_dt(start, date(2026, 11, 20)),
                   "status": "Resolved", "_p": p})
issues.sort(key=lambda i: i["date_reported"])
remap = {}
for n, i in enumerate(issues, 1):
    remap[i["issue_id"]] = n
    i["issue_id"] = n

# ---------------- Maintenance logs ----------------
logs = []
asset_by_id = {a["asset_id"]: a for a in assets}
# Setup logs for assets acquired in 2026
for a in assets:
    if a["date_acquired"] >= date(2026, 1, 1):
        cname = cat_by_id[a["category_id"]][1]
        desc = {
            "Desktop Computer": "Installed OS, MS Office, and laboratory software; configured network settings.",
            "Laptop": "Installed OS and required software; registered unit to faculty borrowing list.",
            "All-in-One PC": "Installed OS, Adobe Creative Cloud, and multimedia software.",
            "Network Switch": "Mounted switch on rack and configured port assignments.",
            "Projector": "Mounted projector on ceiling bracket and aligned display.",
            "Printer": "Installed printer drivers and shared printer over the lab network.",
            "Tablet": "Configured tablet and installed required learning applications.",
        }.get(cname, f"Unpacked, tagged, and connected {cname.lower()} to workstation.")
        done = a["date_acquired"] + timedelta(days=random.randint(1, 7))
        if done <= TODAY:
            logs.append([a["asset_id"], None, random.choice(technicians), "Setup", desc, "0.00", done])
# Preventive maintenance at the start of each semester for computers and projectors
for sem_start in (date(2025, 8, 25), date(2026, 1, 26), date(2026, 8, 24)):
    pool = [a for a in assets if a["category_id"] in (1, 3, 10, 12) and a["date_acquired"] < sem_start and a["status"] != "Retired"]
    for a in random.sample(pool, min(9, len(pool))):
        desc = ("Cleaned projector filter and checked lamp hours." if a["category_id"] == 10
                else "Checked port status and firmware; cleaned rack area." if a["category_id"] == 12
                else "Cleaned internal components, updated OS, and ran antivirus scan.")
        logs.append([a["asset_id"], None, random.choice(technicians), "Preventive", desc,
                     f"{random.choice([0, 0, 150, 250]):.2f}", sem_start + timedelta(days=random.randint(-10, 5))])
# Repair logs for resolved issues
for i in issues:
    if i["status"] == "Resolved":
        p = i["_p"]
        done = i["date_reported"].date() + timedelta(days=random.randint(0, 14))
        done = min(done, TODAY)
        cost = round(random.uniform(*p[2]) / 10) * 10 if p[2][1] else 0
        logs.append([i["asset_id"], i["issue_id"], random.choice(technicians), "Repair", p[1], f"{cost:.2f}", done])
    elif i["status"] == "In Progress":
        done = min(i["date_reported"].date() + timedelta(days=random.randint(0, 3)), TODAY)
        logs.append([i["asset_id"], i["issue_id"], random.choice(technicians), "Repair",
                     "Initial diagnosis done; waiting for replacement parts.", "0.00", done])
# Upgrades on older desktops
older = [a for a in assets if a["category_id"] == 1 and a["date_acquired"] < date(2023, 1, 1) and a["status"] == "Active"]
for a in random.sample(older, min(8, len(older))):
    up = random.choice([("Upgraded RAM from 8GB to 16GB.", (1800, 2400)), ("Upgraded storage to 512GB NVMe SSD.", (2200, 3000)),
                        ("Upgraded OS to Windows 11 Education.", (0, 0))])
    cost = round(random.uniform(*up[1]) / 10) * 10 if up[1][1] else 0
    logs.append([a["asset_id"], None, random.choice(technicians), "Upgrade", up[0], f"{cost:.2f}",
                 rand_date(date(2025, 6, 1), date(2026, 7, 31))])
logs.sort(key=lambda l: l[6])

# ---------------- Write CSVs ----------------
write("laboratories.csv", ["lab_id", "lab_name", "location"], labs)
write("categories.csv", ["category_id", "category_name", "asset_type"], [c[:3] for c in categories])
write("suppliers.csv", ["supplier_id", "supplier_name", "contact_no"], suppliers)
write("assets.csv", ["asset_id", "asset_tag", "name", "brand", "model", "serial_no", "category_id", "lab_id", "supplier_id",
                     "purchase_cost", "date_acquired", "warranty_expiry", "condition_status", "status"],
      [[a[k] for k in ("asset_id", "asset_tag", "name", "brand", "model", "serial_no", "category_id", "lab_id", "supplier_id",
                       "purchase_cost", "date_acquired", "warranty_expiry", "condition_status", "status")] for a in assets])
write("issue_reports.csv", ["issue_id", "asset_id", "reported_by", "description", "date_reported", "status"],
      [[i["issue_id"], i["asset_id"], i["reported_by"], i["description"], i["date_reported"].strftime("%Y-%m-%d %H:%M:%S"), i["status"]] for i in issues])
write("maintenance_logs.csv", ["log_id", "asset_id", "issue_id", "performed_by", "maintenance_type", "description", "cost", "date_done"],
      [[n] + l for n, l in enumerate(logs, 1)])
