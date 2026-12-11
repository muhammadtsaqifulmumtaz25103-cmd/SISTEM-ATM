# MiBank Mini Bank

Aplikasi web ATM berbasis Python dan Streamlit dengan antarmuka MiBank bernuansa cokelat-krem serta penyimpanan data persisten menggunakan database JSON lokal. Logika bisnis menggunakan OOP dan dipisahkan dari antarmuka serta lapisan database. Aplikasi ini tidak terhubung ke jaringan bank sungguhan.

## Struktur proyek

```text
SISTEM-ATM-main/
├── .streamlit/
│   └── config.toml       # Tema dan konfigurasi Streamlit
├── data/
│   └── mibank_db.json    # Database JSON lokal (dibuat otomatis saat pertama dijalankan)
├── database/
│   ├── __init__.py
│   └── json_db.py        # Lapisan persistensi JSON atomik
├── model/                # Model nasabah, rekening, transaksi, laporan
├── pengecualian/         # Custom exception untuk validasi transaksi
├── ui/                   # Seluruh file antarmuka pengguna
│   ├── app.py            # Halaman dan alur UI Streamlit
│   └── styles.css        # Styling UI
├── tests/                # Unit test backend & database JSON
├── docs/                 # Dokumen proyek
├── media/                # Logo MiBank
├── .gitignore            # File/folder lokal yang tidak dilacak Git
├── app.py                # Launcher kompatibilitas untuk UI
├── main.py               # Antarmuka CLI (opsional)
├── requirements.txt      # Dependensi aplikasi
├── run_mibank.bat        # Launcher cepat untuk Windows (klik 2x)
└── README.md
```

## Menjalankan aplikasi web

Gunakan Python 3.10 atau lebih baru.

### Cara cepat (Windows)
Klik 2x file `run_mibank.bat` dari File Explorer, atau jalankan dari folder proyek:

```powershell
py -m streamlit run ui/app.py
```

### Instalasi dependensi (jika belum terpasang)

```powershell
py -m pip install -r requirements.txt
py -m streamlit run ui/app.py
```

Setelah terbuka di browser, Anda dapat:
- **Masuk** menggunakan ID nasabah dan kata sandi (akun bawaan awal: `DEMO-001` atau `DEMO-002`).
- Membuat kata sandi saat pertama kali masuk ke akun lama yang belum memilikinya.
- **Daftar Nasabah** baru dengan kata sandi minimal 8 karakter melalui tab **Daftar Nasabah**.
- Mengunggah atau menghapus foto profil dari panel profil di sidebar. Foto divalidasi, diperkecil, dan disimpan lokal di `data/profiles/`.
- Menyaring **Riwayat Transaksi** dan **Laporan** berdasarkan hari ini, kemarin, bulan lalu, tahun lalu, rentang tanggal, bulan, atau tahun.
- Menggunakan menu **Dashboard**, **Cek Saldo**, **Setor Tunai**, **Tarik Tunai**, **Transfer**, **Riwayat Transaksi**, dan **Laporan**.

Dashboard menampilkan grafik arus kas 7 hari dari transaksi aktual yang tersimpan. Jika belum ada transaksi dalam rentang tersebut, dashboard menampilkan pesan bahwa aktivitas belum tersedia dan tidak menggantinya dengan data ilustrasi.

## Penyimpanan data

Aplikasi web menyimpan seluruh data nasabah, saldo, dan riwayat transaksi secara persisten di file database JSON (`data/mibank_db.json`) menggunakan penulisan atomik (`tempfile` + `os.replace`). File database ini dibuat otomatis saat aplikasi pertama kali dijalankan dengan dua akun awal (`DEMO-001` dan `DEMO-002`).
Kata sandi disimpan sebagai hash PBKDF2-SHA256 bersalt di `data/mibank_credentials.json`, terpisah dari data rekening. Akun lama yang belum memiliki kata sandi akan diminta membuatnya saat pertama kali masuk; pada aplikasi simulasi lokal ini, aktivasi awal hanya meminta ID akun.

MiBank adalah simulasi pembelajaran lokal, bukan sistem autentikasi atau layanan perbankan untuk penggunaan produksi. Jangan gunakan kata sandi atau data keuangan sungguhan.

## Menjalankan aplikasi terminal

```powershell
py main.py
```

## Menjalankan tes

```powershell
py -m unittest discover -s tests -v
```

## Modul utama

- `database/json_db.py`: baca/tulis database JSON atomik, registrasi nasabah, dan seeding awal.
- `model/nasabah.py`: data nasabah dan validasi input.
- `model/rekening.py`: saldo, setoran, penarikan, dan transfer.
- `model/transaksi.py`: model transaksi, serialisasi JSON, dan detail struk.
- `model/laporan.py`: rekap dan riwayat transaksi.
- `pengecualian/exception.py`: exception khusus untuk validasi transaksi.

Jangan masukkan NIK, nomor telepon, kata sandi, atau informasi keuangan sungguhan. Ini adalah proyek latihan, bukan layanan bank produksi.
