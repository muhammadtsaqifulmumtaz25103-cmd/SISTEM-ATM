from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from database import load_accounts, register_account, reset_demo_database, save_accounts


class JsonDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_mibank.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_accounts_seeds_demo_file_when_missing(self):
        accounts = load_accounts(self.db_path)

        self.assertTrue(self.db_path.exists())
        self.assertIn("DEMO-001", accounts)
        self.assertIn("DEMO-002", accounts)
        self.assertEqual(accounts["DEMO-001"].get_saldo(), Decimal("5250000"))
        self.assertEqual(accounts["DEMO-002"].get_saldo(), Decimal("1000000"))

    def test_transactions_and_balances_persist_across_reloads(self):
        accounts = load_accounts(self.db_path)
        accounts["DEMO-001"].setor_tunai("250000")
        accounts["DEMO-001"].transfer(accounts["DEMO-002"], "500000")
        save_accounts(accounts, self.db_path)

        reloaded = load_accounts(self.db_path)

        self.assertEqual(reloaded["DEMO-001"].get_saldo(), Decimal("5000000"))
        self.assertEqual(reloaded["DEMO-002"].get_saldo(), Decimal("1500000"))

        riwayat_pengirim = reloaded["DEMO-001"].get_riwayat()
        self.assertEqual(len(riwayat_pengirim), 2)
        self.assertEqual(riwayat_pengirim[0].get_jenis(), "Setor Tunai")
        self.assertEqual(riwayat_pengirim[1].get_jenis(), "Transfer")
        self.assertIn("Bima Demo", riwayat_pengirim[1].info())

        riwayat_penerima = reloaded["DEMO-002"].get_riwayat()
        self.assertEqual(len(riwayat_penerima), 1)
        self.assertEqual(riwayat_penerima[0].get_jenis(), "Terima Transfer")
        self.assertIn("Alya Demo", riwayat_penerima[0].info())

    def test_register_account_persists_new_customer_and_rejects_duplicates(self):
        accounts, baru = register_account(
            "Citra Lestari",
            "user-003",
            "0812-0000-0003",
            saldo_awal=750000,
            db_path=self.db_path,
        )

        self.assertIn("USER-003", accounts)
        self.assertEqual(baru.get_saldo(), Decimal("750000"))

        raw = json.loads(self.db_path.read_text(encoding="utf-8"))
        self.assertIn("USER-003", raw["accounts"])

        with self.assertRaisesRegex(ValueError, "sudah terdaftar"):
            register_account(
                "Citra Duplikat",
                "USER-003",
                "0812-9999-9999",
                saldo_awal=100000,
                db_path=self.db_path,
            )

    def test_reset_demo_database_restores_initial_accounts(self):
        register_account(
            "Citra Lestari",
            "USER-003",
            "0812-0000-0003",
            saldo_awal=750000,
            db_path=self.db_path,
        )
        reset_accounts = reset_demo_database(self.db_path)

        self.assertEqual(set(reset_accounts.keys()), {"DEMO-001", "DEMO-002"})
        self.assertEqual(reset_accounts["DEMO-001"].get_saldo(), Decimal("5250000"))


if __name__ == "__main__":
    unittest.main()
