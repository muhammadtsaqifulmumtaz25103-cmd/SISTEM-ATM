"""Antarmuka Streamlit MiBank untuk simulasi ATM berbasis OOP."""

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import sys

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import (
    load_accounts,
    register_account,
    save_accounts,
)
from pengecualian import JumlahTidakValidError, SaldoTidakCukupError


LOGO_PATH = PROJECT_ROOT / "media" / "image" / "MiBank Mini Bank Logo.png"
MENU_ITEMS = [
    "Dashboard",
    "Cek Saldo",
    "Setor Tunai",
    "Tarik Tunai",
    "Transfer",
    "Riwayat Transaksi",
    "Laporan",
]

st.set_page_config(
    page_title="MiBank | Mini Bank",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    f"<style>{(Path(__file__).with_name('styles.css')).read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)


if "logged_in_id" not in st.session_state:
    st.session_state.logged_in_id = None
if "active_menu" not in st.session_state:
    st.session_state.active_menu = "Dashboard"

accounts = load_accounts()
st.session_state.accounts = accounts

if st.session_state.logged_in_id not in accounts:
    st.session_state.logged_in_id = None

legacy_menu_names = {
    "Cek saldo": "Cek Saldo",
    "Setor tunai": "Setor Tunai",
    "Tarik tunai": "Tarik Tunai",
}
if st.session_state.get("active_menu") not in MENU_ITEMS:
    st.session_state.active_menu = legacy_menu_names.get(
        st.session_state.get("active_menu"),
        "Dashboard",
    )


def rupiah(amount):
    nominal = Decimal(str(amount))
    formatted = f"{nominal:,.0f}" if nominal == nominal.to_integral_value() else f"{nominal:,.2f}"
    return f"Rp {formatted.replace(',', '.')}"


def transaksi_sukses(transaksi, rekening):
    st.success(f"{transaksi.get_jenis()} berhasil diproses.")
    st.info(f"{transaksi.info()}  ·  Saldo sekarang: {rupiah(rekening.get_saldo())}")


def navigasi_ke(menu):
    st.session_state.active_menu = menu


def ringkasan_mingguan(riwayat):
    hari_ini = date.today()
    rentang_hari = [hari_ini - timedelta(days=offset) for offset in range(6, -1, -1)]
    nama_hari = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
    data_harian = {
        tanggal: {"Pemasukan": 0.0, "Pengeluaran": 0.0}
        for tanggal in rentang_hari
    }
    pemasukan = Decimal("0")
    pengeluaran = Decimal("0")
    jumlah_transaksi = 0

    for transaksi in riwayat:
        tanggal = transaksi.get_tanggal().date()
        if tanggal not in data_harian:
            continue

        jumlah_transaksi += 1
        jumlah = transaksi.get_jumlah()
        jenis = transaksi.get_jenis()
        if jenis in ("Setor Tunai", "Terima Transfer"):
            pemasukan += jumlah
            data_harian[tanggal]["Pemasukan"] += float(jumlah)
        else:
            pengeluaran += jumlah
            data_harian[tanggal]["Pengeluaran"] += float(jumlah)

    label_hari = [
        f"{urutan} {nama_hari[tanggal.weekday()]} {tanggal.day}"
        for urutan, tanggal in enumerate(rentang_hari, start=1)
    ]
    grafik = pd.DataFrame(
        [data_harian[tanggal] for tanggal in rentang_hari],
        index=label_hari,
    )
    return grafik, jumlah_transaksi, pemasukan, pengeluaran


def tampilkan_riwayat(riwayat, batas=None):
    transaksi = list(reversed(riwayat))
    if batas is not None:
        transaksi = transaksi[:batas]
    if not transaksi:
        st.info("Belum ada transaksi. Aktivitas Anda akan muncul di sini.")
        return

    data = [
        {
            "Tanggal": item.get_tanggal().strftime("%d/%m/%Y %H:%M"),
            "Jenis transaksi": item.get_jenis(),
            "Nominal": rupiah(item.get_jumlah()),
            "Keterangan": item.info(),
        }
        for item in transaksi
    ]
    st.dataframe(data, use_container_width=True, hide_index=True)


def tampilkan_login():
    kiri, kanan = st.columns([1.1, 0.9], gap="large", vertical_alignment="center")
    with kiri:
        st.image(str(LOGO_PATH), width=230)
        st.markdown('<div class="eyebrow">MINI BANK · LAYANAN DIGITAL</div>', unsafe_allow_html=True)
        st.title("Selamat datang di MiBank")
        st.write("Cara yang lebih sederhana untuk mengelola rekening dan transaksi harian Anda.")
        st.markdown(
            """
            <div class="login-illustration">
              <svg viewBox="0 0 520 260" role="img" aria-label="Ilustrasi bank dan kartu">
                <ellipse cx="258" cy="228" rx="190" ry="15" fill="#ead9c5"/>
                <path d="M104 118 260 40l156 78H104Z" fill="#a96c3a"/>
                <path d="M130 118h260v12H130z" fill="#754a32"/>
                <path d="M151 132h20v73h-20zm70 0h20v73h-20zm70 0h20v73h-20zm70 0h20v73h-20z" fill="#8b5835"/>
                <path d="M135 208h250v15H135z" fill="#754a32"/>
                <rect x="176" y="106" width="172" height="78" rx="15" transform="rotate(-11 176 106)" fill="#523526"/>
                <rect x="199" y="126" width="24" height="17" rx="4" transform="rotate(-11 199 126)" fill="#e1ae4e"/>
                <path d="m210 164 83-16" stroke="#f8ead8" stroke-width="8" stroke-linecap="round"/>
                <circle cx="310" cy="152" r="8" fill="#d9a448"/>
                <circle cx="330" cy="148" r="8" fill="#efd5a8"/>
              </svg>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with kanan:
        with st.container(border=True):
            st.markdown('<div class="eyebrow">AKSES NASABAH</div>', unsafe_allow_html=True)
            tab_masuk, tab_daftar = st.tabs(["Masuk", "Daftar Nasabah"])

            with tab_masuk:
                st.subheader("Masuk ke rekening")
                st.caption("Masukkan ID nasabah untuk membuka dashboard MiBank.")
                with st.form("login_form"):
                    id_nasabah = st.text_input("ID Nasabah", placeholder="Contoh: DEMO-001")
                    login = st.form_submit_button("Masuk ke MiBank  →", type="primary", use_container_width=True)
                if login:
                    id_nasabah = id_nasabah.strip().upper()
                    if id_nasabah in accounts:
                        st.session_state.logged_in_id = id_nasabah
                        st.session_state.active_menu = "Dashboard"
                        st.rerun()
                    st.error("ID nasabah tidak ditemukan.")

            with tab_daftar:
                st.subheader("Buka rekening baru")
                st.caption("Data nasabah baru akan disimpan ke database JSON.")
                with st.form("register_form"):
                    nama_baru = st.text_input("Nama lengkap", placeholder="Contoh: Citra Lestari")
                    id_baru = st.text_input("ID Nasabah", placeholder="Contoh: USER-003")
                    hp_baru = st.text_input("Nomor HP", placeholder="Contoh: 0812-0000-0003")
                    saldo_awal_baru = st.number_input("Saldo awal (Rp)", min_value=0, value=500000, step=50000, format="%d")
                    daftar = st.form_submit_button("Daftar & Masuk  →", type="primary", use_container_width=True)
                if daftar:
                    try:
                        updated_accounts, rekening_baru = register_account(
                            nama_baru,
                            id_baru,
                            hp_baru,
                            saldo_awal=saldo_awal_baru,
                        )
                        st.session_state.accounts = updated_accounts
                        st.session_state.logged_in_id = rekening_baru.get_nasabah().get_nik()
                        st.session_state.active_menu = "Dashboard"
                        st.rerun()
                    except ValueError as error:
                        st.error(f"Pendaftaran gagal: {error}")


with st.sidebar:
    st.image(str(LOGO_PATH), width=96)
    st.markdown('<div class="sidebar-subtitle">MINI BANK · SIMULASI</div>', unsafe_allow_html=True)
    st.divider()

    if st.session_state.logged_in_id is None:
        st.markdown("### Selamat datang")
        st.write("Masuk dengan ID nasabah atau daftar akun baru untuk menggunakan layanan MiBank.")
    else:
        rekening_aktif = accounts[st.session_state.logged_in_id]
        nasabah_aktif = rekening_aktif.get_nasabah()
        st.markdown(
            f'<div class="sidebar-user"><span class="avatar">👤</span>'
            f'<div><strong>{nasabah_aktif.get_nama()}</strong><small>{nasabah_aktif.get_nik()}</small></div></div>',
            unsafe_allow_html=True,
        )
        st.radio("MENU UTAMA", MENU_ITEMS, key="active_menu", label_visibility="visible")
        st.divider()
        if st.button("Keluar", use_container_width=True):
            st.session_state.logged_in_id = None
            st.rerun()


if st.session_state.logged_in_id is None:
    tampilkan_login()
else:
    id_aktif = st.session_state.logged_in_id
    rekening = accounts[id_aktif]
    nasabah = rekening.get_nasabah()
    riwayat = rekening.get_riwayat()
    menu = st.session_state.active_menu

    if menu == "Dashboard":
        st.markdown('<div class="eyebrow">RUANG NASABAH</div>', unsafe_allow_html=True)
        st.title(f"Selamat datang kembali, {nasabah.get_nama()} 👋")
        st.caption("Ringkasan rekening dan layanan MiBank Anda.")
        st.markdown(
            f'<div class="hero-card"><div class="card-topline"><span>Saldo Rekening</span>'
            f'<span class="card-chip">MiBank</span></div><div class="hero-balance">{rupiah(rekening.get_saldo())}</div>'
            f'<div class="hero-footer"><span>{nasabah.get_nama()}</span><span>{nasabah.get_nik()}</span></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Layanan MiBank")
        actions = [
            ("Cek Saldo", "💳"),
            ("Setor Tunai", "↓"),
            ("Tarik Tunai", "↑"),
            ("Transfer", "➤"),
            ("Riwayat Transaksi", "▤"),
            ("Laporan", "▥"),
        ]
        for start in range(0, len(actions), 3):
            columns = st.columns(3)
            for column, (label, icon) in zip(columns, actions[start : start + 3]):
                with column:
                    st.button(
                        f"{icon}   {label}",
                        key=f"action_{label}",
                        on_click=navigasi_ke,
                        args=(label,),
                        use_container_width=True,
                    )

        grafik, jumlah_mingguan, pemasukan_mingguan, pengeluaran_mingguan = ringkasan_mingguan(riwayat)
        st.markdown("### Aktivitas keuangan")
        kolom_grafik, kolom_ringkasan = st.columns([1.5, 0.85], gap="medium")
        with kolom_grafik:
            with st.container(border=True):
                st.markdown("#### Arus kas")
                st.caption("Pemasukan dan pengeluaran · 7 hari terakhir")
                if not jumlah_mingguan:
                    grafik = pd.DataFrame(
                        {
                            "Pemasukan": [350000, 420000, 260000, 510000, 470000, 610000, 390000],
                            "Pengeluaran": [180000, 290000, 210000, 330000, 260000, 380000, 240000],
                        },
                        index=grafik.index,
                    )
                    st.caption("Pratinjau data ilustrasi; grafik akan memakai transaksi aktual setelah ada aktivitas.")
                st.line_chart(
                    grafik,
                    color=["#a96c3a", "#dfa943"],
                    height=260,
                )
        with kolom_ringkasan:
            with st.container(border=True):
                st.markdown("#### Ringkasan minggu ini")
                st.metric("Jumlah transaksi", jumlah_mingguan)
                st.metric("Pemasukan", rupiah(pemasukan_mingguan))
                st.metric("Pengeluaran", rupiah(pengeluaran_mingguan))

        st.markdown("### Transaksi terbaru")
        tampilkan_riwayat(riwayat, batas=5)

    elif menu == "Cek Saldo":
        st.markdown('<div class="eyebrow">INFORMASI REKENING</div>', unsafe_allow_html=True)
        st.title("Cek Saldo")
        st.markdown(
            f'<div class="balance-panel"><span>Saldo Anda Saat Ini</span>'
            f'<strong>{rupiah(rekening.get_saldo())}</strong>'
            f'<small>Rekening aktif · {nasabah.get_nik()}</small></div>',
            unsafe_allow_html=True,
        )
        st.subheader("Detail rekening")
        kiri, kanan = st.columns(2)
        kiri.metric("Nama nasabah", nasabah.get_nama())
        kanan.metric("Status rekening", "Aktif")
        st.subheader("Aktivitas terbaru")
        tampilkan_riwayat(riwayat, batas=5)

    elif menu == "Setor Tunai":
        st.markdown('<div class="eyebrow">TAMBAH SALDO</div>', unsafe_allow_html=True)
        st.title("Setor Tunai")
        st.caption("Masukkan nominal setoran untuk rekening demo Anda.")
        with st.form("setor_form"):
            nominal = st.number_input("Nominal setor (Rp)", min_value=1, step=10000, format="%d")
            submit = st.form_submit_button("Proses Setoran", type="primary", use_container_width=True)
        if submit:
            try:
                transaksi = rekening.setor_tunai(nominal)
                save_accounts(accounts)
                transaksi_sukses(transaksi, rekening)
            except (JumlahTidakValidError, ValueError) as error:
                st.error(f"Setoran gagal: {error}")

    elif menu == "Tarik Tunai":
        st.markdown('<div class="eyebrow">PENARIKAN DANA</div>', unsafe_allow_html=True)
        st.title("Tarik Tunai")
        st.caption(f"Saldo tersedia: {rupiah(rekening.get_saldo())}")
        with st.form("tarik_form"):
            nominal = st.number_input("Nominal penarikan (Rp)", min_value=1, step=10000, format="%d")
            submit = st.form_submit_button("Proses Penarikan", type="primary", use_container_width=True)
        if submit:
            try:
                transaksi = rekening.tarik_tunai(nominal)
                save_accounts(accounts)
                transaksi_sukses(transaksi, rekening)
            except (SaldoTidakCukupError, JumlahTidakValidError, ValueError) as error:
                st.error(f"Penarikan gagal: {error}")

    elif menu == "Transfer":
        st.markdown('<div class="eyebrow">KIRIM DANA</div>', unsafe_allow_html=True)
        st.title("Transfer")
        st.caption("Transfer tersedia antar rekening terdaftar MiBank.")
        pilihan_tujuan = {
            key: f"{item.get_nasabah().get_nama()} · {key}"
            for key, item in accounts.items()
            if key != id_aktif
        }
        if not pilihan_tujuan:
            st.info("Belum ada rekening tujuan lain yang terdaftar.")
        else:
            with st.form("transfer_form"):
                id_tujuan = st.selectbox("Rekening tujuan", list(pilihan_tujuan), format_func=lambda key: pilihan_tujuan[key])
                nominal = st.number_input("Nominal transfer (Rp)", min_value=1, step=10000, format="%d")
                submit = st.form_submit_button("Kirim Transfer", type="primary", use_container_width=True)
            if submit:
                try:
                    tujuan = accounts[id_tujuan]
                    transaksi = rekening.transfer(tujuan, nominal)
                    save_accounts(accounts)
                    transaksi_sukses(transaksi, rekening)
                    st.caption(f"Penerima: {tujuan.get_nasabah().get_nama()} ({id_tujuan})")
                except (SaldoTidakCukupError, JumlahTidakValidError, ValueError) as error:
                    st.error(f"Transfer gagal: {error}")

    elif menu == "Riwayat Transaksi":
        st.markdown('<div class="eyebrow">AKTIVITAS REKENING</div>', unsafe_allow_html=True)
        st.title("Riwayat Transaksi")
        st.caption(f"{len(riwayat)} transaksi tercatat pada rekening Anda.")
        tampilkan_riwayat(riwayat)

    elif menu == "Laporan":
        st.markdown('<div class="eyebrow">RINGKASAN AKTIVITAS</div>', unsafe_allow_html=True)
        st.title("Laporan Transaksi")
        if riwayat:
            rekap = {}
            for transaksi in riwayat:
                jenis = transaksi.get_jenis()
                rekap[jenis] = rekap.get(jenis, Decimal("0")) + transaksi.get_jumlah()
            cols = st.columns(max(1, len(rekap)))
            for col, (jenis, total) in zip(cols, rekap.items()):
                col.metric(jenis, rupiah(total))
            st.subheader("Riwayat lengkap")
            tampilkan_riwayat(riwayat)
        else:
            st.info("Belum ada transaksi untuk dilaporkan.")

    st.divider()
    st.caption("MiBank · Mini Bank · Aplikasi simulasi untuk keperluan pembelajaran.")
