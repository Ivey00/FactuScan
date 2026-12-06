from app.modules.invoices.schemas import ExtractedField, ExtractedFields, VatGroup
from app.modules.reviews.schemas import EditableFields


def editable(fields: ExtractedFields) -> EditableFields:
    values = {name: getattr(fields, name).value for name in EditableFields.model_fields if name != "vat"}
    return EditableFields(**values, vat=[{"rate": group.rate, "amount": group.amount.value} for group in fields.vat])


def apply_fields(original: ExtractedFields, submitted: EditableFields):
    fields = original.model_copy(deep=True)
    changes = []
    for name in EditableFields.model_fields:
        if name == "vat":
            before = [{"rate": group.rate, "amount": group.amount.value} for group in original.vat]
            after = [group.model_dump() for group in submitted.vat]
            if before != after:
                fields.vat = [VatGroup(rate=group.rate, amount=ExtractedField(value=group.amount,
                    confidence=0, source="human", evidence="Montant de TVA saisi manuellement.")) for group in submitted.vat]
                changes.append((name, [group.model_dump() for group in original.vat], [group.model_dump() for group in fields.vat]))
            continue
        old, value = getattr(original, name), getattr(submitted, name)
        if old.value != value:
            new = ExtractedField(value=value, confidence=old.confidence, source="human",
                                 evidence="Valeur saisie manuellement ; la confiance de lecture initiale est conservée.")
            setattr(fields, name, new)
            changes.append((name, old.model_dump(), new.model_dump()))
    return fields, changes
