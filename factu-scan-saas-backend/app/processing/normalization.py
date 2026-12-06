import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation


def normalized(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def money(text: str) -> str | None:
    value = re.sub(r"[^\d,.+-]", "", text)
    if "," in value and "." in value:
        decimal = "," if value.rfind(",") > value.rfind(".") else "."
        thousands = "." if decimal == "," else ","
        value = value.replace(thousands, "").replace(decimal, ".")
    elif "," in value or "." in value:
        separator = "," if "," in value else "."
        parts = value.split(separator)
        if len(parts[-1]) == 2:
            value = "".join(parts[:-1]) + "." + parts[-1]
        elif all(len(part) == 3 for part in parts[1:]):
            value = "".join(parts)
        else:
            return None
    try:
        result = Decimal(value)
        if not result.is_finite() or abs(result) > Decimal("1e15"):
            return None
        return str(result.quantize(Decimal("0.01")))
    except InvalidOperation:
        return None


def invoice_date(value: str) -> str | None:
    parts = re.split(r"[/.-]", value)
    if len(parts) != 3:
        return None
    try:
        if len(parts[0]) == 4:
            year, month, day = map(int, parts)
        else:
            day, month, year = map(int, parts)
            if year < 100:
                year += 2000
        return date(year, month, day).isoformat()
    except ValueError:
        return None
