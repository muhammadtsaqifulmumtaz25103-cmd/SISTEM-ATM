import unittest
from decimal import Decimal

from ui.formatting import rupiah


class RupiahFormattingTests(unittest.TestCase):
    def test_formats_integer_and_decimal_amounts_with_indonesian_separators(self):
        self.assertEqual(rupiah(125000), "Rp 125.000")
        self.assertEqual(rupiah(Decimal("1234567.50")), "Rp 1.234.567,50")

    def test_rejects_non_finite_amounts(self):
        for amount in ("NaN", "Infinity"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                rupiah(amount)


if __name__ == "__main__":
    unittest.main()
