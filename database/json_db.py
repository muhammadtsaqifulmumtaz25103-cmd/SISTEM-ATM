"""Database JSON lokal dengan penulisan atomik untuk menyimpan data rekening dan transaksi."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import tempfile
import threading

from model import Nasabah, Rekening, Transaksi

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "mibank_db.json"

_DB_LOCK = threading.Lock()


def seed_default_accounts() -> dict[str, Rekening]:
    """Membuat akun demo bawaan MiBank."""
    alya = Nasabah("Alya Demo", "DEMO-001", "08xx-xxx-0001")
    bima = Nasabah("Bima Demo", "DEMO-002", "08xx-xxx-0002")
    return {
        "DEMO-001": Rekening(alya, saldo_awal=5250000),
        "DEMO-002": Rekening(bima, saldo_awal=1000000),
    }


def _serialize_accounts(accounts: dict[str, Rekening]) -> dict:
    serialized = {}
    for account_id, rekening in accounts.items():
        nasabah = rekening.get_nasabah()
        serialized[account_id] = {
            "nasabah": {
                "nama": nasabah.get_nama(),
                "nik": nasabah.get_nik(),
                "no_hp": nasabah.get_no_hp(),
            },
            "saldo": str(rekening.get_saldo()),
            "riwayat": [item.to_dict() for item in rekening.get_riwayat()],
        }
    return {
        "version": 1,
        "updated_at": datetime.now().isoformat(),
        "accounts": serialized,
    }


def _deserialize_accounts(payload: dict) -> dict[str, Rekening]:
    raw_accounts = payload.get("accounts", {})
    accounts: dict[str, Rekening] = {}
    for account_id, item in raw_accounts.items():
        data_nasabah = item["nasabah"]
        nasabah = Nasabah(
            data_nasabah["nama"],
            data_nasabah["nik"],
            data_nasabah["no_hp"],
        )
        riwayat = [Transaksi.from_dict(tx) for tx in item.get("riwayat", [])]
        accounts[account_id] = Rekening(
            nasabah,
            saldo_awal=item.get("saldo", "0"),
            riwayat=riwayat,
        )
    return accounts


def _write_json_atomic(db_path: Path, payload: dict) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{db_path.stem}_",
        suffix=".tmp",
        dir=str(db_path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, db_path)
    except Exception:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
        raise


def save_accounts(
    accounts: dict[str, Rekening],
    db_path: str | Path = DEFAULT_DB_PATH,
) -> None:
    """Menyimpan seluruh rekening dan riwayat transaksi ke file JSON secara atomik."""
    target = Path(db_path)
    payload = _serialize_accounts(accounts)
    with _DB_LOCK:
        _write_json_atomic(target, payload)


def load_accounts(db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, Rekening]:
    """Memuat seluruh rekening dari file JSON, atau membuat data demo awal jika belum ada."""
    target = Path(db_path)
    with _DB_LOCK:
        if not target.exists() or target.stat().st_size == 0:
            accounts = seed_default_accounts()
            _write_json_atomic(target, _serialize_accounts(accounts))
            return accounts

        with target.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return _deserialize_accounts(payload)


def register_account(
    nama: str,
    nik: str,
    no_hp: str,
    saldo_awal: int | float | str = 0,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> tuple[dict[str, Rekening], Rekening]:
    """Mendaftarkan nasabah dan rekening baru lalu menyimpannya ke database JSON."""
    target = Path(db_path)
    normalized_id = str(nik).strip().upper() if isinstance(nik, str) else ""
    if not normalized_id:
        raise ValueError("ID nasabah tidak boleh kosong.")

    with _DB_LOCK:
        if target.exists() and target.stat().st_size > 0:
            with target.open("r", encoding="utf-8") as handle:
                accounts = _deserialize_accounts(json.load(handle))
        else:
            accounts = seed_default_accounts()

        if normalized_id in accounts:
            raise ValueError(f"ID nasabah '{normalized_id}' sudah terdaftar.")

        nasabah = Nasabah(nama, normalized_id, no_hp)
        rekening = Rekening(nasabah, saldo_awal=saldo_awal)
        accounts[normalized_id] = rekening
        _write_json_atomic(target, _serialize_accounts(accounts))
        return accounts, rekening


def reset_demo_database(db_path: str | Path = DEFAULT_DB_PATH) -> dict[str, Rekening]:
    """Mengembalikan isi database JSON ke akun demo awal."""
    target = Path(db_path)
    accounts = seed_default_accounts()
    with _DB_LOCK:
        _write_json_atomic(target, _serialize_accounts(accounts))
    return accounts
