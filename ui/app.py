"""Antarmuka Streamlit MiBank untuk simulasi ATM berbasis OOP."""

import base64
from datetime import date, timedelta
from decimal import Decimal
from html import escape
from pathlib import Path
import sys

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import (
    MAX_PROFILE_PHOTO_SIZE,
    delete_profile_photo,
    has_password,
    load_accounts,
    profile_photo_path,
    register_account,
    save_profile_photo,
    save_accounts,
    set_password,
    validate_password,
    verify_password,
)
from pengecualian import JumlahTidakValidError, SaldoTidakCukupError
from ui.formatting import rupiah
from ui.transaction_filters import (
    MONTH_OPTIONS,
    PERIOD_OPTIONS,
    filter_transactions_by_period,
)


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
    initial_sidebar_state="auto",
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


def transaksi_sukses(transaksi, rekening):
    st.success(f"{transaksi.get_jenis()} berhasil diproses.")
    st.info(f"{transaksi.info()}  ·  Saldo sekarang: {rupiah(rekening.get_saldo())}")


def navigasi_ke(menu):
    st.session_state.active_menu = menu


def judul_halaman(label, judul, deskripsi):
    st.markdown(
        f'<div class="page-intro"><div class="eyebrow">{escape(label)}</div>'
        f'<h1>{escape(judul)}</h1><p>{escape(deskripsi)}</p></div>',
        unsafe_allow_html=True,
    )


def tampilan_saldo(amount):
    if st.session_state.get("hide_balance", False):
        return "Rp •••••••"
    return rupiah(amount)


def ringkasan_mingguan(riwayat):
    hari_ini = date.today()
    awal_minggu = hari_ini - timedelta(days=6)
    pemasukan = Decimal("0")
    pengeluaran = Decimal("0")
    jumlah_transaksi = 0

    for transaksi in riwayat:
        tanggal = transaksi.get_tanggal().date()
        if not awal_minggu <= tanggal <= hari_ini:
            continue

        jumlah_transaksi += 1
        jumlah = transaksi.get_jumlah()
        jenis = transaksi.get_jenis()
        if jenis in ("Setor Tunai", "Terima Transfer"):
            pemasukan += jumlah
        else:
            pengeluaran += jumlah

    return jumlah_transaksi, pemasukan, pengeluaran


def visualisasi_arus_kas(pemasukan, pengeluaran):
    total = pemasukan + pengeluaran
    if total <= 0:
        st.info("Belum ada transaksi dalam 7 hari terakhir.")
        return

    keliling = 2 * 3.141592653589793 * 54
    panjang_pemasukan = keliling * float(pemasukan / total)
    panjang_pengeluaran = keliling - panjang_pemasukan
    label = (
        f"Pemasukan {rupiah(pemasukan)}; "
        f"pengeluaran {rupiah(pengeluaran)} selama 7 hari terakhir."
    )
    st.markdown(
        f'<div class="cashflow-chart" role="img" aria-label="{escape(label)}">'
        '<div class="cashflow-donut">'
        '<svg viewBox="0 0 140 140" aria-hidden="true">'
        '<circle class="cashflow-track" cx="70" cy="70" r="54"></circle>'
        f'<circle class="cashflow-income" cx="70" cy="70" r="54" '
        f'stroke-dasharray="{panjang_pemasukan:.2f} {keliling:.2f}"></circle>'
        f'<circle class="cashflow-expense" cx="70" cy="70" r="54" '
        f'stroke-dasharray="{panjang_pengeluaran:.2f} {keliling:.2f}" '
        f'stroke-dashoffset="-{panjang_pemasukan:.2f}"></circle>'
        '</svg><div class="cashflow-center"><strong>7 hari</strong>'
        '<span>arus kas</span></div></div>'
        '<div class="cashflow-legend">'
        '<div class="cashflow-legend-item"><span class="cashflow-dot income"></span>'
        f'<div><span>Pemasukan</span><strong>{rupiah(pemasukan)}</strong></div></div>'
        '<div class="cashflow-legend-item"><span class="cashflow-dot expense"></span>'
        f'<div><span>Pengeluaran</span><strong>{rupiah(pengeluaran)}</strong></div></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )


def tampilkan_riwayat(riwayat, batas=None):
    transaksi = list(reversed(riwayat))
    if batas is not None:
        transaksi = transaksi[:batas]
    if not transaksi:
        st.markdown(
            '<div class="transaction-empty"><span class="transaction-empty-icon">↗</span>'
            '<strong>Belum ada transaksi</strong>'
            '<span>Aktivitas rekening akan tampil di sini setelah transaksi pertama.</span></div>',
            unsafe_allow_html=True,
        )
        return

    baris_transaksi = []
    for item in transaksi:
        jenis = item.get_jenis()
        pemasukan = jenis in ("Setor Tunai", "Terima Transfer")
        kelas = "income" if pemasukan else "expense"
        ikon = "↓" if pemasukan else "↑"
        if jenis == "Transfer":
            keterangan = f"Ke {item.get_nama_tujuan()}"
        elif jenis == "Terima Transfer":
            keterangan = f"Dari {item.get_nama_pengirim()}"
        elif jenis == "Setor Tunai":
            keterangan = "Setoran tunai"
        elif jenis == "Tarik Tunai":
            keterangan = "Penarikan tunai"
        else:
            keterangan = "Transaksi rekening"

        nominal = f"{'+' if pemasukan else '−'} {rupiah(item.get_jumlah())}"
        tanggal = item.get_tanggal().strftime("%d/%m/%Y · %H:%M")
        baris_transaksi.append(
            f'<div class="transaction-row">'
            f'<div class="transaction-icon {kelas}" aria-hidden="true">{ikon}</div>'
            f'<div class="transaction-copy">'
            f'<strong>{escape(jenis)}</strong>'
            f'<span>{escape(keterangan)}</span>'
            f'</div>'
            f'<div class="transaction-value">'
            f'<strong class="{kelas}">{nominal}</strong>'
            f'<span>{tanggal}</span>'
            f'</div>'
            f'</div>'
        )
    st.markdown(
        f'<div class="transaction-list">{"".join(baris_transaksi)}</div>',
        unsafe_allow_html=True,
    )


def pilih_periode_transaksi(riwayat, key_prefix):
    hari_ini = date.today()
    periode = st.selectbox(
        "Periode transaksi",
        PERIOD_OPTIONS,
        key=f"{key_prefix}_period",
    )
    tahun_tersedia = {hari_ini.year}
    tahun_tersedia.update(item.get_tanggal().year for item in riwayat)
    daftar_tahun = list(
        range(max(tahun_tersedia), min(tahun_tersedia) - 1, -1)
    )

    tanggal_awal = None
    tanggal_akhir = None
    bulan_pilihan = None
    tahun_pilihan = None
    if periode == "Pilih rentang tanggal":
        tanggal_pilihan = st.date_input(
            "Rentang tanggal",
            value=(hari_ini, hari_ini),
            key=f"{key_prefix}_date_range",
        )
        if isinstance(tanggal_pilihan, (tuple, list)) and len(tanggal_pilihan) == 2:
            tanggal_awal, tanggal_akhir = tanggal_pilihan
    elif periode == "Pilih bulan dan tahun":
        bulan_col, tahun_col = st.columns(2)
        with bulan_col:
            bulan_pilihan = st.selectbox(
                "Bulan",
                range(1, 13),
                index=hari_ini.month - 1,
                format_func=lambda bulan: MONTH_OPTIONS[bulan - 1],
                key=f"{key_prefix}_month",
            )
        with tahun_col:
            tahun_pilihan = st.selectbox(
                "Tahun",
                daftar_tahun,
                key=f"{key_prefix}_month_year",
            )
    elif periode == "Pilih tahun":
        tahun_pilihan = st.selectbox(
            "Tahun",
            daftar_tahun,
            key=f"{key_prefix}_year",
        )

    transaksi_terfilter = filter_transactions_by_period(
        riwayat,
        periode,
        today=hari_ini,
        start_date=tanggal_awal,
        end_date=tanggal_akhir,
        selected_month=bulan_pilihan,
        selected_year=tahun_pilihan,
    )
    return periode, transaksi_terfilter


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
                st.caption(
                    "Masukkan ID dan kata sandi. Akun lama yang belum memilikinya "
                    "akan diminta membuat kata sandi saat login pertama."
                )
                with st.form("login_form"):
                    id_nasabah = st.text_input("ID Nasabah", placeholder="Contoh: DEMO-001")
                    kata_sandi = st.text_input("Kata sandi", type="password")
                    login = st.form_submit_button("Masuk ke MiBank  →", type="primary", use_container_width=True)
                if login:
                    id_nasabah = id_nasabah.strip().upper()
                    st.session_state.pop("password_setup_id", None)
                    if id_nasabah not in accounts:
                        st.error("ID nasabah tidak ditemukan.")
                    elif not has_password(id_nasabah):
                        st.session_state.password_setup_id = id_nasabah
                        st.rerun()
                    elif verify_password(id_nasabah, kata_sandi):
                        st.session_state.logged_in_id = id_nasabah
                        st.session_state.active_menu = "Dashboard"
                        st.session_state.pop("password_setup_id", None)
                        st.rerun()
                    else:
                        st.error("Kata sandi salah. Silakan coba kembali.")

                id_aktivasi = st.session_state.get("password_setup_id")
                if id_aktivasi in accounts:
                    st.divider()
                    st.subheader("Buat kata sandi")
                    st.caption(
                        f"Akun {id_aktivasi} belum memiliki kata sandi. "
                        "Buat kata sandi untuk mengaktifkan perlindungan login."
                    )
                    with st.form("legacy_password_setup_form"):
                        kata_sandi_baru = st.text_input(
                            "Kata sandi baru",
                            type="password",
                            key="legacy_password",
                        )
                        konfirmasi_sandi = st.text_input(
                            "Ulangi kata sandi",
                            type="password",
                            key="legacy_password_confirmation",
                        )
                        aktivasi = st.form_submit_button(
                            "Simpan kata sandi",
                            type="primary",
                            use_container_width=True,
                        )
                    if aktivasi:
                        try:
                            validate_password(kata_sandi_baru)
                            if kata_sandi_baru != konfirmasi_sandi:
                                raise ValueError("Kata sandi dan konfirmasi tidak sama.")
                            set_password(id_aktivasi, kata_sandi_baru)
                            st.session_state.logged_in_id = id_aktivasi
                            st.session_state.active_menu = "Dashboard"
                            st.session_state.pop("password_setup_id", None)
                            st.rerun()
                        except ValueError as error:
                            st.error(f"Kata sandi gagal disimpan: {error}")

            with tab_daftar:
                st.subheader("Buka rekening baru")
                st.caption("Buat kata sandi untuk melindungi akses ke rekening.")
                with st.form("register_form"):
                    nama_baru = st.text_input("Nama lengkap", placeholder="Contoh: Citra Lestari")
                    id_baru = st.text_input("ID Nasabah", placeholder="Contoh: USER-003")
                    hp_baru = st.text_input("Nomor HP", placeholder="Contoh: 0812-0000-0003")
                    saldo_awal_baru = st.number_input("Saldo awal (Rp)", min_value=0, value=500000, step=50000, format="%d")
                    sandi_baru = st.text_input("Kata sandi", type="password")
                    konfirmasi_sandi_baru = st.text_input("Ulangi kata sandi", type="password")
                    daftar = st.form_submit_button("Daftar & Masuk  →", type="primary", use_container_width=True)
                if daftar:
                    try:
                        validate_password(sandi_baru)
                        if sandi_baru != konfirmasi_sandi_baru:
                            raise ValueError("Kata sandi dan konfirmasi tidak sama.")
                        updated_accounts, rekening_baru = register_account(
                            nama_baru,
                            id_baru,
                            hp_baru,
                            saldo_awal=saldo_awal_baru,
                        )
                        set_password(
                            rekening_baru.get_nasabah().get_nik(),
                            sandi_baru,
                        )
                        st.session_state.accounts = updated_accounts
                        st.session_state.logged_in_id = rekening_baru.get_nasabah().get_nik()
                        st.session_state.active_menu = "Dashboard"
                        st.session_state.pop("password_setup_id", None)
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
        foto_profil = profile_photo_path(st.session_state.logged_in_id)
        if foto_profil:
            avatar_html = (
                '<span class="avatar avatar-photo">'
                f'<img alt="" src="data:image/jpeg;base64,'
                f'{base64.b64encode(foto_profil.read_bytes()).decode("ascii")}"></span>'
            )
        else:
            avatar_html = (
                f'<span class="avatar">{escape(nasabah_aktif.get_nama()[:1].upper())}</span>'
            )
        st.markdown(
            f'<div class="sidebar-user">{avatar_html}'
            f'<div><strong>{escape(nasabah_aktif.get_nama())}</strong>'
            f'<small>{escape(nasabah_aktif.get_nik())}</small></div></div>',
            unsafe_allow_html=True,
        )
        with st.expander("Foto profil"):
            with st.form("profile_photo_form"):
                foto_diunggah = st.file_uploader(
                    "Pilih foto",
                    type=["jpg", "jpeg", "png", "webp"],
                    help=f"JPG, PNG, atau WEBP. Maksimal {MAX_PROFILE_PHOTO_SIZE // (1024 * 1024)} MB.",
                )
                simpan_foto = st.form_submit_button(
                    "Simpan foto",
                    type="primary",
                    use_container_width=True,
                )
            if simpan_foto:
                try:
                    if foto_diunggah is None:
                        raise ValueError("Pilih foto profil terlebih dahulu.")
                    save_profile_photo(
                        st.session_state.logged_in_id,
                        foto_diunggah.getvalue(),
                    )
                    st.rerun()
                except ValueError as error:
                    st.error(f"Foto profil gagal disimpan: {error}")
            if foto_profil and st.button(
                "Hapus foto",
                key="delete_profile_photo",
                use_container_width=True,
            ):
                delete_profile_photo(st.session_state.logged_in_id)
                st.rerun()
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
        judul_halaman(
            "DASHBOARD",
            f"Halo, {nasabah.get_nama()} 👋",
            "Pantau saldo dan kelola aktivitas rekening Anda.",
        )
        st.toggle("Sembunyikan saldo", key="hide_balance")
        st.markdown(
            f'<div class="hero-card"><div class="card-topline"><span>Saldo Rekening</span>'
            f'<span class="card-chip">REKENING AKTIF</span></div>'
            f'<div class="hero-balance">{tampilan_saldo(rekening.get_saldo())}</div>'
            f'<div class="hero-footer"><span>{escape(nasabah.get_nama())}</span>'
            f'<span>{escape(nasabah.get_nik())}</span></div></div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Akses cepat")
        st.caption("Pilih layanan yang ingin Anda gunakan.")
        actions = [
            ("Cek Saldo", ":material/account_balance_wallet:", "Lihat saldo dan detail rekening"),
            ("Setor Tunai", ":material/add_circle:", "Tambah saldo ke rekening"),
            ("Tarik Tunai", ":material/remove_circle:", "Tarik dana dari rekening"),
            ("Transfer", ":material/swap_horiz:", "Kirim dana ke nasabah lain"),
            ("Riwayat Transaksi", ":material/history:", "Telusuri aktivitas rekening"),
            ("Laporan", ":material/assessment:", "Lihat ringkasan keuangan"),
        ]
        for start in range(0, len(actions), 2):
            columns = st.columns(2)
            for column, (label, icon, description) in zip(columns, actions[start : start + 2]):
                with column:
                    with st.container(border=True):
                        st.button(
                            label,
                            key=f"action_{label}",
                            on_click=navigasi_ke,
                            args=(label,),
                            icon=icon,
                            use_container_width=True,
                        )
                        st.caption(description)

        jumlah_mingguan, pemasukan_mingguan, pengeluaran_mingguan = ringkasan_mingguan(riwayat)
        st.markdown("### Aktivitas 7 hari terakhir")
        kolom_grafik, kolom_ringkasan = st.columns([1.5, 0.85], gap="medium")
        with kolom_grafik:
            with st.container(border=True):
                st.markdown("#### Komposisi arus kas")
                st.caption("Perbandingan pemasukan dan pengeluaran aktual.")
                visualisasi_arus_kas(pemasukan_mingguan, pengeluaran_mingguan)
        with kolom_ringkasan:
            with st.container(border=True):
                st.markdown("#### Ringkasan")
                st.metric("Jumlah transaksi", jumlah_mingguan)
                st.metric(
                    "Arus bersih",
                    rupiah(pemasukan_mingguan - pengeluaran_mingguan),
                )

        st.markdown("### Transaksi terbaru")
        tampilkan_riwayat(riwayat, batas=5)

    elif menu == "Cek Saldo":
        judul_halaman(
            "REKENING",
            "Rekening utama",
            "Pantau saldo, informasi pemilik, dan aktivitas rekening Anda.",
        )
        st.toggle("Sembunyikan saldo", key="hide_balance")
        st.markdown(
            '<div class="account-overview-card">'
            '<div class="account-overview-top"><span class="account-brand">MiBank</span>'
            '<span class="account-status"><i></i> Rekening aktif</span></div>'
            '<span class="account-balance-label">Saldo tersedia</span>'
            f'<strong class="account-balance">{tampilan_saldo(rekening.get_saldo())}</strong>'
            '<div class="account-overview-bottom">'
            f'<div><small>Pemilik rekening</small><span>{escape(nasabah.get_nama())}</span></div>'
            f'<div><small>ID nasabah</small><span>{escape(nasabah.get_nik())}</span></div>'
            '</div></div>',
            unsafe_allow_html=True,
        )
        jumlah_mingguan, pemasukan_mingguan, pengeluaran_mingguan = ringkasan_mingguan(riwayat)
        detail_cols = st.columns(3)
        detail_cols[0].metric("Transaksi · 7 hari", jumlah_mingguan)
        detail_cols[1].metric("Pemasukan · 7 hari", rupiah(pemasukan_mingguan))
        detail_cols[2].metric("Pengeluaran · 7 hari", rupiah(pengeluaran_mingguan))
        st.markdown("### Layanan rekening")
        action_cols = st.columns(2)
        for col, label, icon in (
            (action_cols[0], "Setor Tunai", ":material/add_circle:"),
            (action_cols[1], "Transfer", ":material/swap_horiz:"),
        ):
            col.button(
                label,
                icon=icon,
                key=f"balance_action_{label}",
                on_click=navigasi_ke,
                args=(label,),
                use_container_width=True,
            )
        st.markdown("### Aktivitas terbaru")
        st.caption("Lima transaksi terakhir pada rekening Anda.")
        tampilkan_riwayat(riwayat, batas=5)

    elif menu == "Setor Tunai":
        judul_halaman(
            "TRANSAKSI",
            "Setor tunai",
            "Tambahkan dana ke saldo rekening simulasi Anda.",
        )
        form_col, info_col = st.columns([1.2, 0.8], gap="large")
        with form_col:
            with st.form("setor_form"):
                st.markdown("#### Nominal setoran")
                st.caption("Masukkan jumlah dana yang ingin ditambahkan.")
                nominal = st.number_input(
                    "Nominal (Rp)",
                    min_value=1,
                    step=50000,
                    format="%d",
                )
                submit = st.form_submit_button(
                    "Setor sekarang",
                    type="primary",
                    use_container_width=True,
                )
        with info_col:
            with st.container(border=True):
                st.markdown("#### Rekening tujuan")
                st.markdown(f"**{nasabah.get_nama()}**")
                st.caption(f"ID nasabah · {nasabah.get_nik()}")
                st.metric("Saldo saat ini", tampilan_saldo(rekening.get_saldo()))
                st.markdown(
                    '<div class="service-note"><strong>Informasi</strong>'
                    '<span>Setoran langsung menambah saldo rekening. Tidak ada biaya pada simulasi ini.</span></div>',
                    unsafe_allow_html=True,
                )
        if submit:
            try:
                transaksi = rekening.setor_tunai(nominal)
                save_accounts(accounts)
                transaksi_sukses(transaksi, rekening)
            except (JumlahTidakValidError, ValueError) as error:
                st.error(f"Setoran gagal: {error}")

    elif menu == "Tarik Tunai":
        judul_halaman(
            "TRANSAKSI",
            "Tarik tunai",
            "Tarik dana dari rekening simulasi Anda.",
        )
        form_col, info_col = st.columns([1.2, 0.8], gap="large")
        with form_col:
            with st.form("tarik_form"):
                st.markdown("#### Nominal penarikan")
                st.caption("Pastikan nominal tidak melebihi saldo tersedia.")
                nominal = st.number_input(
                    "Nominal (Rp)",
                    min_value=1,
                    step=50000,
                    format="%d",
                )
                submit = st.form_submit_button(
                    "Tarik sekarang",
                    type="primary",
                    use_container_width=True,
                )
        with info_col:
            with st.container(border=True):
                st.markdown("#### Saldo tersedia")
                st.markdown(
                    f'<div class="operation-balance">{tampilan_saldo(rekening.get_saldo())}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div class="service-note"><strong>Informasi</strong>'
                    '<span>Penarikan yang melebihi saldo akan ditolak. Tidak ada biaya pada simulasi ini.</span></div>',
                    unsafe_allow_html=True,
                )
        if submit:
            try:
                transaksi = rekening.tarik_tunai(nominal)
                save_accounts(accounts)
                transaksi_sukses(transaksi, rekening)
            except (SaldoTidakCukupError, JumlahTidakValidError, ValueError) as error:
                st.error(f"Penarikan gagal: {error}")

    elif menu == "Transfer":
        judul_halaman(
            "TRANSAKSI",
            "Transfer",
            "Kirim dana ke rekening MiBank lain dengan mudah.",
        )
        pilihan_tujuan = {
            key: f"{item.get_nasabah().get_nama()} · {key}"
            for key, item in accounts.items()
            if key != id_aktif
        }
        if not pilihan_tujuan:
            st.info("Belum ada rekening tujuan lain yang terdaftar.")
        else:
            form_col, info_col = st.columns([1.2, 0.8], gap="large")
            with form_col:
                id_tujuan = st.selectbox(
                    "Pilih rekening tujuan",
                    list(pilihan_tujuan),
                    format_func=lambda key: pilihan_tujuan[key],
                )
                tujuan = accounts[id_tujuan]
                with st.form("transfer_form"):
                    st.markdown("#### Detail transfer")
                    nominal = st.number_input(
                        "Nominal transfer (Rp)",
                        min_value=1,
                        step=50000,
                        format="%d",
                    )
                    submit = st.form_submit_button(
                        "Kirim transfer",
                        type="primary",
                        use_container_width=True,
                    )
            with info_col:
                with st.container(border=True):
                    st.markdown("#### Penerima")
                    st.markdown(
                        f'<div class="recipient-card"><span class="recipient-avatar">'
                        f'{escape(tujuan.get_nasabah().get_nama()[:1].upper())}</span>'
                        f'<div><strong>{escape(tujuan.get_nasabah().get_nama())}</strong>'
                        f'<small>{escape(id_tujuan)}</small></div></div>',
                        unsafe_allow_html=True,
                    )
                    st.metric("Saldo Anda", tampilan_saldo(rekening.get_saldo()))
                    st.markdown(
                        '<div class="service-note"><strong>Sebelum transfer</strong>'
                        '<span>Periksa kembali nama dan ID penerima sebelum melanjutkan.</span></div>',
                        unsafe_allow_html=True,
                    )
            if submit:
                try:
                    transaksi = rekening.transfer(tujuan, nominal)
                    save_accounts(accounts)
                    transaksi_sukses(transaksi, rekening)
                except (SaldoTidakCukupError, JumlahTidakValidError, ValueError) as error:
                    st.error(f"Transfer gagal: {error}")

    elif menu == "Riwayat Transaksi":
        judul_halaman(
            "AKTIVITAS REKENING",
            "Riwayat transaksi",
            "Telusuri aktivitas rekening dan lihat arus dana masuk maupun keluar.",
        )
        st.markdown("### Pilih periode")
        periode, transaksi_periode = pilih_periode_transaksi(
            riwayat,
            "history",
        )
        total_pemasukan = sum(
            (
                item.get_jumlah()
                for item in transaksi_periode
                if item.get_jenis() in ("Setor Tunai", "Terima Transfer")
            ),
            Decimal("0"),
        )
        total_pengeluaran = sum(
            (
                item.get_jumlah()
                for item in transaksi_periode
                if item.get_jenis() in ("Tarik Tunai", "Transfer")
            ),
            Decimal("0"),
        )
        ringkasan_cols = st.columns(3)
        ringkasan_cols[0].metric("Jumlah transaksi", len(transaksi_periode))
        ringkasan_cols[1].metric("Pemasukan", rupiah(total_pemasukan))
        ringkasan_cols[2].metric("Pengeluaran", rupiah(total_pengeluaran))
        st.markdown("### Daftar transaksi")
        filter_col, search_col = st.columns([0.75, 1.25])
        with filter_col:
            filter_jenis = st.selectbox(
                "Tampilkan",
                ("Semua transaksi", "Pemasukan", "Pengeluaran"),
                key="history_type",
            )
        with search_col:
            pencarian = st.text_input(
                "Cari transaksi",
                placeholder="Cari jenis atau nama rekening",
                key="history_search",
            ).strip().casefold()

        transaksi_terfilter = []
        for item in transaksi_periode:
            pemasukan = item.get_jenis() in ("Setor Tunai", "Terima Transfer")
            if filter_jenis == "Pemasukan" and not pemasukan:
                continue
            if filter_jenis == "Pengeluaran" and pemasukan:
                continue
            if pencarian and pencarian not in item.info().casefold():
                continue
            transaksi_terfilter.append(item)

        st.caption(
            f"Periode: {periode}. Menampilkan {len(transaksi_terfilter)} "
            f"dari {len(transaksi_periode)} transaksi."
        )
        tampilkan_riwayat(transaksi_terfilter)

    elif menu == "Laporan":
        judul_halaman(
            "RINGKASAN AKTIVITAS",
            "Laporan transaksi",
            "Ringkasan pemasukan dan pengeluaran berdasarkan periode pilihan.",
        )
        st.markdown("### Pilih periode")
        periode, transaksi_periode = pilih_periode_transaksi(
            riwayat,
            "report",
        )
        total_pemasukan = sum(
            (
                transaksi.get_jumlah()
                for transaksi in transaksi_periode
                if transaksi.get_jenis() in ("Setor Tunai", "Terima Transfer")
            ),
            Decimal("0"),
        )
        total_pengeluaran = sum(
            (
                transaksi.get_jumlah()
                for transaksi in transaksi_periode
                if transaksi.get_jenis() in ("Tarik Tunai", "Transfer")
            ),
            Decimal("0"),
        )
        ringkasan_cols = st.columns(3)
        ringkasan_cols[0].metric("Jumlah transaksi", len(transaksi_periode))
        ringkasan_cols[1].metric("Total pemasukan", rupiah(total_pemasukan))
        ringkasan_cols[2].metric("Total pengeluaran", rupiah(total_pengeluaran))
        st.markdown(f"### Aktivitas · {escape(periode)}")
        if transaksi_periode:
            tampilkan_riwayat(transaksi_periode)
        else:
            st.markdown(
                '<div class="transaction-empty"><span class="transaction-empty-icon">▤</span>'
                '<strong>Tidak ada transaksi pada periode ini</strong>'
                '<span>Pilih periode lain untuk melihat aktivitas rekening.</span></div>',
                unsafe_allow_html=True,
            )

    st.divider()
    st.caption("MiBank · Mini Bank · Aplikasi simulasi untuk keperluan pembelajaran.")
