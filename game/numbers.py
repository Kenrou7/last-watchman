"""Formato corto de cantidades grandes (monedas, costos) para que entren en la UI."""

EXACT_BELOW = 100_000  # hasta acá se muestra el número entero, sin abreviar
SUFFIXES = ("k", "M", "B", "T")  # miles, millones, miles de millones, billones


def compact(amount: int) -> str:
    """`compact(1234) == "1234"`, `compact(2_500_000) == "2.5M"`.

    Pasado el último sufijo usa notación científica: el texto nunca crece sin límite.
    """
    if amount < 0:
        raise ValueError(f"cantidad negativa: {amount}")
    if amount < EXACT_BELOW:
        return str(amount)
    value = float(amount)
    for suffix in SUFFIXES:
        value /= 1000
        if round(value, 1) < 1000:  # 999_960 sería "1000.0k": pasa a "1M"
            text = f"{value:.1f}".removesuffix(".0")
            return text + suffix
    return f"{amount:.2e}"
