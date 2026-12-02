# MiBank Mini Bank

Aplikasi ATM simulasi berbasis Python dan Streamlit dengan antarmuka MiBank bernuansa cokelat-krem. Logika bisnis menggunakan OOP dan dipisahkan dari antarmuka. Aplikasi tidak terhubung ke bank dan tidak memindahkan uang sungguhan.

## Struktur proyek

```text
SISTEM-ATM-main/
├── .streamlit/
│   └── config.toml       # Tema dan konfigurasi Streamlit
├── model/                # Model nasabah, rekening, transaksi, laporan
├── pengecualian/         # Custom exception untuk validasi transaksi
├── ui/                   # Seluruh file antarmuka pengguna
│   ├── app.py            # Halaman dan alur UI Streamlit
│   └── styles.css        # Styling UI
├── tests/                # Unit test backend
├── docs/                 # Dokumen proyek
├── media/                # Logo MiBank
├── .gitignore            # File/folder lokal yang tidak dilacak Git
├── app.py                # Launcher kompatibilitas untuk UI
├── main.py               # Antarmuka CLI (opsional)
├── requirements.txt      # Dependensi aplikasi
└── README.md
```

## Menjalankan aplikasi web

Gunakan Python 3.10 atau lebih baru. Dari folder proyek:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run ui/app.py
```

Login dengan mengetik `DEMO-001` (Alya Demo) atau `DEMO-002` (Bima Demo). Login hanya simulasi berbasis ID, bukan autentikasi aman untuk penggunaan nyata. Menu MiBank mencakup dashboard, cek saldo, setor, tarik, transfer, riwayat, dan laporan transaksi.

Dashboard menampilkan grafik arus kas 7 hari dari transaksi pada sesi demo. Sebelum transaksi pertama, grafik memakai data ilustrasi yang diberi label pratinjau; ringkasan nominal tetap berdasarkan transaksi aktual.

## Penyimpanan data

Versi saat ini menyimpan rekening dan riwayat transaksi di `st.session_state`. Data bertahan selama sesi browser aktif dan diinisialisasi ulang untuk sesi baru. SQLite belum diaktifkan; database lokal dapat ditambahkan sebagai pengembangan agar data tetap tersimpan setelah aplikasi ditutup.

## Menjalankan aplikasi terminal

```powershell
python main.py
```

## Menjalankan tes

```powershell
python -m unittest discover -s tests
```

## Modul utama

- `model/nasabah.py`: data nasabah demo.
- `model/rekening.py`: saldo, setoran, penarikan, dan transfer.
- `model/transaksi.py`: model transaksi dan detail struk.
- `model/laporan.py`: rekap dan riwayat transaksi.
- `pengecualian/exception.py`: exception khusus untuk validasi transaksi.

Jangan masukkan NIK, nomor telepon, kata sandi, atau informasi keuangan sungguhan. Ini adalah proyek latihan, bukan layanan bank produksi.
