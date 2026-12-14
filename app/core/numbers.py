import math
from decimal import Decimal, InvalidOperation


def parse_localized_number(text):
    if not isinstance(text, str):
        return None

    normalized = (
        text.strip()
        .replace("€", "")
        .replace(" ", "")
        .replace("\u00a0", "")
        .replace("\u202f", "")
        .replace("'", "")
    )
    if not normalized:
        return None

    comma = normalized.rfind(",")
    period = normalized.rfind(".")
    if comma >= 0 and period >= 0:
        decimal_separator = "," if comma > period else "."
        grouping_separator = "." if decimal_separator == "," else ","
        normalized = normalized.replace(grouping_separator, "")
        if normalized.count(decimal_separator) != 1:
            return None
        normalized = normalized.replace(decimal_separator, ".")
    elif comma >= 0 or period >= 0:
        separator = "," if comma >= 0 else "."
        if normalized.count(separator) > 1:
            groups = normalized.split(separator)
            if not all(len(group) == 3 for group in groups[1:]):
                return None
            normalized = "".join(groups)
        else:
            normalized = normalized.replace(separator, ".")

    try:
        value = float(Decimal(normalized))
    except (InvalidOperation, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None
