from datetime import date, timedelta
from decimal import Decimal
import random

FIRST = ["AZUR", "ASTER", "ALMA", "SAFRAN", "CEDRE", "LUMEN", "ORION", "AMBRE", "IRIS", "SABLE",
         "NACRE", "CITRINE", "RIVAGE", "MOSAIC", "OPALE", "TERRE", "PERLE", "ATOME", "CORAIL", "ONDE"]
SECOND = ["SERVICES", "CONSEIL", "NUMERIQUE", "SYSTEMES", "CREATION", "PARTENAIRES", "INGENIERIE",
          "SOLUTIONS", "ATELIER", "TRAVAUX", "EQUIPEMENTS", "LOGISTIQUE", "ETUDES", "HABITAT", "ENERGIE",
          "COMMUNICATION", "MAINTENANCE", "MOBILIER", "FORMATION", "FOURNITURES"]
LAYOUTS = ["classic", "two_columns", "english", "sidebar", "minimal"]
DEGRADATIONS = ["rotation", "blur", "noise", "low_resolution"]


def decimal(value):
    return format(Decimal(value).quantize(Decimal("0.01")), "f")


def content(index: int, seed: int):
    rng = random.Random(seed * 100000 + index)
    source_id = f"FS-{index + 1:06d}"
    supplier = f"{FIRST[index % len(FIRST)]} {SECOND[(index // len(FIRST)) % len(SECOND)]} SARL"
    currency = rng.choices(["MAD", "EUR", "USD"], [8, 1, 1])[0]
    patterns = [f"FAC-2026-{index + 1:05d}", f"FS/2026/{index + 1:05d}",
                f"INV/2026/{index + 1:05d}", f"AV-26-{index + 1:06d}", f"F-{index + 1:07d}"]
    rates = rng.choice([["20"], ["10"], ["0"], ["20", "10"]])
    items, grouped = [], {}
    for row in range(rng.randint(3, 6)):
        quantity = rng.randint(1, 5)
        unit = Decimal(rng.randint(1000, 200000)) / 100
        rate = rates[row % len(rates)]
        amount = quantity * unit
        items.append({"description": ["Prestation de conseil", "Maintenance materiel", "Etude technique",
                     "Developpement logiciel", "Installation reseau", "Formation equipe"][row],
                      "quantity": quantity, "unit": decimal(unit), "amount": decimal(amount), "rate": rate})
        grouped[rate] = grouped.get(rate, Decimal(0)) + amount
    ht = sum(Decimal(item["amount"]) for item in items)
    vat = [{"rate": rate, "base": decimal(base), "amount": decimal(base * Decimal(rate) / 100)}
           for rate, base in sorted(grouped.items(), key=lambda item: Decimal(item[0]))]
    tax = sum(Decimal(group["amount"]) for group in vat)
    issued = date(2026, 1, 1) + timedelta(days=rng.randrange(290))
    return {"source_id": source_id, "layout": LAYOUTS[index % 5], "degradation": DEGRADATIONS[(index // 5) % 4],
            "supplier": supplier, "ice": "00" + str(rng.randrange(10**12, 10**13)),
            "invoice_number": patterns[index % 5], "invoice_date": issued.isoformat(),
            "due_date": (issued + timedelta(days=15)).isoformat(), "amount_ht": decimal(ht),
            "amount_ttc": decimal(ht + tax), "currency": currency, "vat": vat, "items": items,
            "customer": f"CABINET {SECOND[(index + 7) % len(SECOND)]}",
            "customer_ice": "00" + str(rng.randrange(10**12, 10**13)),
            "city": rng.choice(["Casablanca", "Rabat", "Agadir", "Tanger", "Fes"])}
