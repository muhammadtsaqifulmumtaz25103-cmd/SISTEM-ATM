"""Model transaksi dan struk yang dapat ditampilkan di terminal."""

from datetime import datetime
from decimal import Decimal


class Transaksi:
    def __init__(self, jenis, jumlah, tanggal=None):
        self.__jenis = jenis
        self.__jumlah = Decimal(str(jumlah))
        if tanggal is None:
            self.__tanggal = datetime.now()
        elif isinstance(tanggal, str):
            self.__tanggal = datetime.fromisoformat(tanggal)
        else:
            self.__tanggal = tanggal

    def get_jenis(self):
        return self.__jenis

    def get_jumlah(self):
        return self.__jumlah

    def get_tanggal(self):
        return self.__tanggal

    def to_dict(self):
        return {
            "jenis": self.__jenis,
            "jumlah": str(self.__jumlah),
            "tanggal": self.__tanggal.isoformat(),
        }

    @classmethod
    def from_dict(cls, data):
        jenis = data["jenis"]
        jumlah = data["jumlah"]
        tanggal = data.get("tanggal")
        if jenis == "Transfer":
            return TransaksiTransfer(jumlah, data["nama_tujuan"], tanggal=tanggal)
        if jenis == "Terima Transfer":
            return TransaksiMasuk(jumlah, data["nama_pengirim"], tanggal=tanggal)
        return cls(jenis, jumlah, tanggal=tanggal)

    def info(self):
        tanggal = self.__tanggal.strftime("%d %b %Y, %H:%M")
        return f"{tanggal} | {self.__jenis:<16} | Rp{self.__jumlah:,.2f}"


class TransaksiTransfer(Transaksi):
    def __init__(self, jumlah, nama_tujuan, tanggal=None):
        super().__init__("Transfer", jumlah, tanggal=tanggal)
        self.__nama_tujuan = nama_tujuan

    def get_nama_tujuan(self):
        return self.__nama_tujuan

    def to_dict(self):
        data = super().to_dict()
        data["nama_tujuan"] = self.__nama_tujuan
        return data

    def info(self):
        return f"{super().info()} → {self.__nama_tujuan}"


class TransaksiMasuk(Transaksi):
    def __init__(self, jumlah, nama_pengirim, tanggal=None):
        super().__init__("Terima Transfer", jumlah, tanggal=tanggal)
        self.__nama_pengirim = nama_pengirim

    def get_nama_pengirim(self):
        return self.__nama_pengirim

    def to_dict(self):
        data = super().to_dict()
        data["nama_pengirim"] = self.__nama_pengirim
        return data

    def info(self):
        return f"{super().info()} ← {self.__nama_pengirim}"
