from decimal import Decimal, InvalidOperation
import re
import unicodedata


def same_value(field, predicted, expected):
    if predicted is None or expected is None:
        return predicted == expected
    if field in {"amount_ht", "amount_ttc", "vat"}:
        try:
            return Decimal(predicted) == Decimal(expected)
        except InvalidOperation:
            return False
    if field == "supplier":
        def clean(text):
            return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip().casefold()
        return clean(predicted) == clean(expected)
    return predicted == expected


def correctness(row, truth):
    if row["field"] == "vat":
        expected = next((group["amount"] for group in truth["vat"] if Decimal(group["rate"]) == Decimal(row["rate"])), None)
    else:
        expected = truth[row["field"]]
    return same_value(row["field"], row["value"], expected)


def vat_correct(predicted, expected):
    def values(groups, extracted):
        return sorted((Decimal(group["rate"]), Decimal(group["amount"]["value"] if extracted else group["amount"])) for group in groups)
    try:
        return values(predicted, True) == values(expected, False)
    except (InvalidOperation, TypeError):
        return False
