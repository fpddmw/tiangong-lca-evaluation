"""Physical unit conversion and shared evaluation error taxonomy."""

from decimal import Decimal

from .frozen import require
from .native import number

ALLOWED_ERRORS = (KeyError, ValueError, ArithmeticError, IndexError, TypeError)

UNITS = {
    "kg": ("mass", Decimal("1")),
    "t": ("mass", Decimal("1000")),
    "g": ("mass", Decimal("0.001")),
    "mg": ("mass", Decimal("0.000001")),
    "kWh": ("energy", Decimal("3.6")),
    "MWh": ("energy", Decimal("3600")),
    "MJ": ("energy", Decimal("1")),
    "GJ": ("energy", Decimal("1000")),
    "kJ": ("energy", Decimal("0.001")),
    "J": ("energy", Decimal("0.000001")),
    "L": ("volume", Decimal("1")),
    "m3": ("volume", Decimal("1000")),
    "m³": ("volume", Decimal("1000")),
}
KNOWN_QUANTITIES = frozenset(dim for dim, _ in UNITS.values())


def convert(amount, source_unit, target_unit, quantity=None):
    """Convert a finite scalar between compatible physical units using exact Decimal scaling."""
    val = number(amount)
    require(
        isinstance(source_unit, str) and source_unit.strip() and isinstance(target_unit, str) and target_unit.strip(),
        "units must be non-empty strings",
    )
    if source_unit == target_unit:
        if quantity:
            if quantity in KNOWN_QUANTITIES:
                require(source_unit in UNITS and UNITS[source_unit][0] == quantity, f"unit {source_unit} does not match {quantity}")
            elif source_unit in UNITS:
                require(UNITS[source_unit][0] == quantity, f"unit {source_unit} does not match {quantity}")
        return float(val)
    require(source_unit in UNITS and target_unit in UNITS, f"unsupported unit conversion {source_unit} -> {target_unit}")
    src_q, src_f = UNITS[source_unit]
    dst_q, dst_f = UNITS[target_unit]
    require(src_q == dst_q, f"incompatible dimensions {source_unit} ({src_q}) vs {target_unit} ({dst_q})")
    if quantity:
        require(src_q == quantity, f"unit {source_unit} does not match {quantity}")
    return float(Decimal(str(val)) * src_f / dst_f)
