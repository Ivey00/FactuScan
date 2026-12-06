from datetime import date, timedelta
from decimal import Decimal

from app.modules.invoices.schemas import ExtractedFields, IssueView


def validate(fields: ExtractedFields, duplicate=False, confirmed_fields: set[str] | None = None) -> list[IssueView]:
    issues = []
    confirmed_fields = confirmed_fields or set()

    def issue(code, field, message):
        issues.append(IssueView(code=code, field=field, message=message))

    for name in ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]:
        field = getattr(fields, name)
        if not field.value:
            issue("missing_field", name, "Champ non détecté : vérification humaine nécessaire.")
        elif field.source == "inferred" and name not in confirmed_fields:
            issue("inferred_value", name, "Montant calculé à partir des autres totaux, non lu directement sur le document : validation humaine obligatoire.")
        if field.value and field.confidence < 0.8 and name not in confirmed_fields:
            issue("low_confidence", name, "Confiance d’extraction inférieure à 80 %.")
    if fields.ice.value and (not fields.ice.value.isdigit() or len(fields.ice.value) != 15):
        issue("invalid_ice", "ice", "L’ICE doit contenir exactement 15 chiffres.")
    if fields.invoice_date.value:
        value = date.fromisoformat(fields.invoice_date.value)
        if value < date(2000, 1, 1) or value > date.today() + timedelta(days=7):
            issue("implausible_date", "invoice_date", "Date hors de la plage admise (depuis 2000, au plus 7 jours dans le futur).")
    if not fields.vat:
        issue("missing_vat", "vat", "TVA par taux non détectée (y compris un taux nul).")
    elif any(group.amount.value is None or (group.amount.confidence < 0.8 and "vat" not in confirmed_fields) for group in fields.vat):
        issue("low_vat_confidence", "vat", "Un montant de TVA doit être vérifié.")
    if "vat" not in confirmed_fields and any(group.amount.source == "inferred" for group in fields.vat):
        issue("inferred_value", "vat", "TVA calculée à partir des autres totaux : validation humaine obligatoire.")
    if fields.amount_ht.value and fields.amount_ttc.value and fields.vat and all(v.amount.value for v in fields.vat):
        ht, ttc = Decimal(fields.amount_ht.value), Decimal(fields.amount_ttc.value)
        tax = sum(Decimal(v.amount.value) for v in fields.vat)
        if abs(ht + tax - ttc) > Decimal("0.01"):
            issue("totals_mismatch", "amount_ttc", "HT + TVA diffère du TTC de plus de 0,01.")
        # A single explicitly stated rate applies to the whole HT. Multiple rates
        # need per-rate bases, so checking each against the whole HT would be wrong.
        if len(fields.vat) == 1:
            rate = Decimal(fields.vat[0].rate) / 100
            if abs(ht * rate - tax) > Decimal("0.01") or abs(ht * (1 + rate) - ttc) > Decimal("0.01"):
                issue("vat_rate_mismatch", "vat", "Les montants ne correspondent pas au taux de TVA explicitement indiqué (tolérance 0,01).")
    if duplicate:
        issue("duplicate", "invoice_number", "Une facture de ce fournisseur porte déjà ce numéro.")
    return issues
