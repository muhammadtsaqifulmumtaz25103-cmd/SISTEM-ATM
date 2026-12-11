"""Formatting helpers for the MiBank user interface."""

from decimal import Decimal


def rupiah(amount):
    nominal = Decimal(str(amount))
    if not nominal.is_finite():
        raise ValueError("Nominal rupiah harus berupa angka yang valid.")

    decimals = 0 if nominal == nominal.to_integral_value() else 2
    formatted = f"{nominal:,.{decimals}f}"
    integer, separator, fraction = formatted.partition(".")
    integer = integer.replace(",", ".")
    decimal_part = f",{fraction}" if separator else ""
    return f"Rp {integer}{decimal_part}"
