"""Date filtering helpers shared by transaction history and reports."""

from __future__ import annotations

from datetime import date, timedelta

PERIOD_OPTIONS = (
    "Semua waktu",
    "Hari ini",
    "Kemarin",
    "Bulan lalu",
    "Tahun lalu",
    "Pilih rentang tanggal",
    "Pilih bulan dan tahun",
    "Pilih tahun",
)

MONTH_OPTIONS = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)


def filter_transactions_by_period(
    transactions,
    period: str,
    *,
    today: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    selected_month: int | None = None,
    selected_year: int | None = None,
):
    current_day = today or date.today()
    if period == "Semua waktu":
        return list(transactions)
    if period == "Hari ini":
        start = end = current_day
    elif period == "Kemarin":
        start = end = current_day - timedelta(days=1)
    elif period == "Bulan lalu":
        end = current_day.replace(day=1) - timedelta(days=1)
        start = end.replace(day=1)
    elif period == "Tahun lalu":
        start = date(current_day.year - 1, 1, 1)
        end = date(current_day.year - 1, 12, 31)
    elif period == "Pilih rentang tanggal":
        if start_date is None or end_date is None:
            return []
        start, end = sorted((start_date, end_date))
    elif period == "Pilih bulan dan tahun":
        if selected_month is None or selected_year is None:
            return []
        start = date(selected_year, selected_month, 1)
        if selected_month == 12:
            end = date(selected_year, 12, 31)
        else:
            end = date(selected_year, selected_month + 1, 1) - timedelta(days=1)
    elif period == "Pilih tahun":
        if selected_year is None:
            return []
        start = date(selected_year, 1, 1)
        end = date(selected_year, 12, 31)
    else:
        raise ValueError(f"Pilihan periode tidak dikenal: {period}")

    return [
        transaction
        for transaction in transactions
        if start <= transaction.get_tanggal().date() <= end
    ]
