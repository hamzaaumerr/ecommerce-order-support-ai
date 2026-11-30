from datetime import datetime


def format_brl(value):
    if value is None:
        return "Not available"
    return f"R$ {float(value):,.2f}"


def format_date(value):
    if not value:
        return "Not available"
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).strftime(
            "%d %b %Y, %H:%M"
        )
    except ValueError:
        return str(value)


def format_days(value):
    if value is None:
        return "Not available"
    return f"{value:.1f} days"
