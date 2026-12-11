from datetime import date, datetime
import unittest

from model.transaksi import Transaksi
from ui.transaction_filters import filter_transactions_by_period


class TransactionFilterTests(unittest.TestCase):
    def setUp(self):
        self.transactions = [
            Transaksi("Setor Tunai", 10, datetime(2026, 12, 12, 9, 0)),
            Transaksi("Tarik Tunai", 20, datetime(2026, 12, 11, 9, 0)),
            Transaksi("Transfer", 30, datetime(2026, 11, 30, 23, 59)),
            Transaksi("Setor Tunai", 40, datetime(2025, 6, 15, 12, 0)),
        ]
        self.today = date(2026, 12, 12)

    def test_quick_filters_cover_today_yesterday_previous_month_and_year(self):
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions, "Hari ini", today=self.today
            ),
            [self.transactions[0]],
        )
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions, "Kemarin", today=self.today
            ),
            [self.transactions[1]],
        )
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions, "Bulan lalu", today=self.today
            ),
            [self.transactions[2]],
        )
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions, "Tahun lalu", today=self.today
            ),
            [self.transactions[3]],
        )

    def test_custom_range_month_and_year_filters(self):
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions,
                "Pilih rentang tanggal",
                start_date=date(2026, 12, 12),
                end_date=date(2026, 12, 11),
            ),
            self.transactions[:2],
        )
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions,
                "Pilih bulan dan tahun",
                selected_month=6,
                selected_year=2025,
            ),
            [self.transactions[3]],
        )
        self.assertEqual(
            filter_transactions_by_period(
                self.transactions,
                "Pilih tahun",
                selected_year=2026,
            ),
            self.transactions[:3],
        )

    def test_previous_month_filter_crosses_calendar_year(self):
        december_transaction = Transaksi(
            "Setor Tunai",
            50,
            datetime(2025, 12, 31, 23, 59),
        )

        self.assertEqual(
            filter_transactions_by_period(
                [december_transaction],
                "Bulan lalu",
                today=date(2026, 1, 5),
            ),
            [december_transaction],
        )


if __name__ == "__main__":
    unittest.main()
