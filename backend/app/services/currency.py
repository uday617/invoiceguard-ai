from decimal import Decimal

_ZERO_DECIMAL = {"BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW", "PYG", "RWF", "UGX", "UYI", "VND", "VUV", "XAF", "XOF", "XPF"}
_THREE_DECIMAL = {"BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"}
_FOUR_DECIMAL = {"CLF"}

def currency_quantum(currency: str | None) -> Decimal:
    code = (currency or "").strip().upper()
    digits = 0 if code in _ZERO_DECIMAL else 3 if code in _THREE_DECIMAL else 4 if code in _FOUR_DECIMAL else 2
    return Decimal(1).scaleb(-digits)

def currency_tolerance(currency: str | None) -> Decimal:
    """Allow at most one currency minor unit for rounded invoice comparisons."""
    return currency_quantum(currency)
