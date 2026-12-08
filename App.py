import streamlit as st
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pdfplumber
import re
try:
    from windows_toasts import Toast, WindowsToaster
    TOAST_AVAILABLE = True
except Exception:
    Toast = None
    WindowsToaster = None
    TOAST_AVAILABLE = False
import sqlite3
from urllib.parse import urlsplit
from urllib.request import urlopen
from urllib.error import URLError

st.set_page_config(layout="wide")


st.markdown(
    '<h2 style="text-align: center; font-size: 100px;">PANDA NGANTUK</h2>',
    unsafe_allow_html=True
)

folder_data = Path(__file__).parent / "data"
matkul_per_prodi = {
    "IK": ["DDP 1", "Kalkulus 1", "MD 1", "PSD"],
    "SI": ["DDP 1", "Kalkulus 1", "MD 1", "ManBis", "Kombistek"],
}

kelas_ai = {
    "DDP 1": "DDP 1 - G",
    "Kalkulus Multivariat": None,
    "Struktur Linier": None,
    "Logika & Struktur Diskret": None,
    "MPK Agama": None,
}


def cari_kelas(npm):
    for prodi in ["IK", "SI", "AI"]:
        lokasi_pdf = folder_data / f"{prodi}.pdf"

        with pdfplumber.open(lokasi_pdf) as pdf:
            kolom = {}

            for halaman in pdf.pages:
                for tabel in halaman.extract_tables():
                    for baris in tabel:
                        # Rapikan spasi dan baris baru di setiap sel PDF
                        sel = [" ".join((isi or "").split()) for isi in baris]

                        if "NPM" in sel:
                            kolom = {judul: i for i, judul in enumerate(sel)}
                            continue

                        if "NPM" not in kolom or kolom["NPM"] >= len(sel):
                            continue

                        if sel[kolom["NPM"]].replace(" ", "") == npm:
                            if prodi == "AI":
                                return prodi, kelas_ai.copy()

                            kelas = {}
                            for matkul in matkul_per_prodi[prodi]:
                                i = kolom.get(matkul)
                                if i is not None and i < len(sel) and sel[i]:
                                    kelas[matkul] = sel[i]
                                else:
                                    kelas[matkul] = "Belum tercantum"

                            return prodi, kelas

    return None

lokasi_db = Path(__file__).parent / "pengingat.db"

with sqlite3.connect(lokasi_db) as db:
    db.execute("""
        CREATE TABLE IF NOT EXISTS sumber_kalender (
            npm TEXT PRIMARY KEY,
            url TEXT NOT NULL
        )
    """)

with st.form("form_jadwal"):
    npm = st.text_input("Masukkan NPM kamu").strip()
    url_baru = st.text_input(
        "URL kalender SCELE",
        type="password",
        help="Isi saat pertama kali. Untuk sinkronisasi berikutnya, boleh dikosongkan."
    ).strip()
    dikirim = st.form_submit_button("Sinkronkan jadwal")

if dikirim:
    # Bersihkan tampilan lama sebelum memproses NPM yang baru dikirim.
    st.session_state.pop("isi_kalender", None)

    if not npm.isdigit():
        st.warning("Masukkan NPM dalam bentuk angka.")
        st.stop()

    hasil = cari_kelas(npm)
    if hasil is None:
        st.warning("NPM tidak ditemukan di daftar IK, SI, atau AI.")
        st.stop()

    with sqlite3.connect(lokasi_db) as db:
        tersimpan = db.execute(
            "SELECT url FROM sumber_kalender WHERE npm = ?", (npm,)
        ).fetchone()

    url = url_baru or (tersimpan[0] if tersimpan else "")

    if not url:
        st.warning("Untuk sinkronisasi pertama, masukkan URL kalender SCELE kamu.")
        st.stop()

    alamat = urlsplit(url)
    if alamat.scheme != "https" or alamat.netloc != "scele.cs.ui.ac.id":
        st.warning("Gunakan URL dari tombol Get calendar URL di SCELE Fasilkom.")
        st.stop()

    try:
        with urlopen(url, timeout=15) as respons:
            isi_kalender = respons.read().decode("utf-8-sig")
    except (URLError, TimeoutError, UnicodeError, ValueError):
        st.error("Kalender belum bisa diambil. Cek koneksi dan URL, lalu coba lagi.")
        st.stop()

    if not isi_kalender.lstrip().startswith("BEGIN:VCALENDAR"):
        st.error("Tautan ini tidak mengirim kalender. Salin hasil Get calendar URL dari SCELE.")
        st.stop()

    # Simpan URL hanya setelah terbukti menghasilkan kalender.
    with sqlite3.connect(lokasi_db) as db:
        db.execute(
            "INSERT OR REPLACE INTO sumber_kalender (npm, url) VALUES (?, ?)",
            (npm, url)
        )

    prodi, kelas = hasil
    st.session_state["prodi"] = prodi
    st.session_state["kelas_mahasiswa"] = kelas
    st.session_state["isi_kalender"] = isi_kalender

if "isi_kalender" not in st.session_state:
    st.stop()

st.write(f"**Kelas kamu — {st.session_state['prodi']}**")
for matkul, nama_kelas in st.session_state["kelas_mahasiswa"].items():
    if nama_kelas is None:
        st.write(f"**{matkul}**")
    else:
        st.write(f"**{matkul}:** {nama_kelas}")

line_kalender = st.session_state["isi_kalender"].splitlines()

def format_waktu(baris):
    kode = baris.removeprefix("DTSTART:")
    waktu = datetime.strptime(kode, "%Y%m%dT%H%M%SZ")
    waktu_utc = waktu.replace(tzinfo=timezone.utc)
    waktu_wib = waktu_utc.astimezone(timezone(timedelta(hours=7)))
    return waktu_wib.strftime("%d %B %Y, %H:%M WIB")

def sisa_waktu(baris):
    kode = baris.removeprefix("DTSTART:")
    tenggat = datetime.strptime(kode, "%Y%m%dT%H%M%SZ")
    tenggat = tenggat.replace(tzinfo=timezone.utc)

    sisa = tenggat - datetime.now(timezone.utc)

    if sisa <= timedelta(0):
        return "Sudah berakhir"

    total_menit = int(sisa.total_seconds() // 60)
    if total_menit == 0:
        return "Kurang dari 1 menit"

    hari, sisa_menit = divmod(total_menit, 1440)
    jam, menit = divmod(sisa_menit, 60)
    return f"{hari} hari, {jam} jam, {menit} menit"

def sudah_berakhir(baris_tanggal):
    kode = baris_tanggal.removeprefix("DTSTART:")
    tenggat = datetime.strptime(kode, "%Y%m%dT%H%M%SZ")
    tenggat = tenggat.replace(tzinfo=timezone.utc)
    return tenggat <= datetime.now(timezone.utc)


def tingkat_pengingat(baris_tanggal):
    kode = baris_tanggal.removeprefix("DTSTART:")
    tenggat = datetime.strptime(kode, "%Y%m%dT%H%M%SZ")
    tenggat = tenggat.replace(tzinfo=timezone.utc)
    sisa = tenggat - datetime.now(timezone.utc)

    if sisa <= timedelta(0):
        return None
    if sisa <= timedelta(days=1):
        return "Mendesak"
    if sisa <= timedelta(days=3):
        return "Dalam 3 hari"
    if sisa <= timedelta(days=7):
        return "Dalam 7 hari"
    return None

def pesan_kosong(teks):
    with st.container(border=True):
        st.markdown(teks, text_alignment="center", width="stretch")

def cari_field(daftar_baris, i, field):
    for posisi in range(i + 1, len(daftar_baris)):
        baris = daftar_baris[posisi]
        if baris == "END:VEVENT":
            break
        if baris.startswith(field + ":"):
            return baris
    return None

def cari_dtstart(daftar_baris, i):
    return cari_field(daftar_baris, i, "DTSTART")

def tugas_beda_kelas(judul, kategori, kelas_mahasiswa):
    matkul_dari_kategori = {
        "Kalkulus_1-GSL2027": "Kalkulus 1",
        "MatDis_1-GSL2027": "MD 1",
        "2026-GSL-PSD": "PSD",
    }

    # Mengenali [Kelas G] atau (KELAS G), termasuk variasi huruf kecil/besar.
    label = re.search(r"[\[(]\s*kelas\s+([A-Z])\s*[\])]", judul, re.IGNORECASE)
    if label is None:
        return False

    matkul = matkul_dari_kategori.get(kategori)
    kelas_pdf = kelas_mahasiswa.get(matkul, "")

    # Contoh: "Kalk 1 - E" → "E"
    kelas_user = re.search(r"-\s*([A-Z])\s*$", kelas_pdf, re.IGNORECASE)
    if kelas_user is None:
        return False

    return label.group(1).upper() != kelas_user.group(1).upper()

jadwal_pengingat = []
#TUGAS

st.markdown(
    '<h2 style="text-align: center; font-size: 22px;">TUGAS</h2>',
    unsafe_allow_html=True
)
kelas_mahasiswa = st.session_state.get("kelas_mahasiswa", {})
jumlah_tugas = 0
jumlah_disembunyikan = 0
tugas_tampil = 0

for i, baris in enumerate(line_kalender):
    if not baris.startswith("SUMMARY:"):
        continue

    judul = baris.removeprefix("SUMMARY:").strip()
    if not judul.endswith(" is due"):
        continue

    jumlah_tugas += 1
    nama_tugas = judul.removesuffix(" is due")
    baris_kategori = cari_field(line_kalender, i, "CATEGORIES")
    kategori = (baris_kategori or "").removeprefix("CATEGORIES:").strip()

    if tugas_beda_kelas(nama_tugas, kategori, kelas_mahasiswa):
        jumlah_disembunyikan += 1
        continue

    tanggal = cari_dtstart(line_kalender, i)
    if tanggal and sudah_berakhir(tanggal):
        continue

    tugas_tampil += 1    
    if tanggal:
        jadwal_pengingat.append((npm, "Tugas", nama_tugas, kategori, tanggal))
    tanggal = cari_dtstart(line_kalender, i)

    # Semua tugas yang lolos filter ditampilkan di sini.
    kiri, kanan = st.columns(2)
    kiri.write(f"**{nama_tugas}**")
    kiri.caption(kategori)

    tanggal = cari_dtstart(line_kalender, i)
    if tanggal:
        kanan.markdown(format_waktu(tanggal), text_alignment="right", width="stretch")
        tingkat = tingkat_pengingat(tanggal)
        teks_sisa = f"Sisa waktu: {sisa_waktu(tanggal)}"

        if tingkat == "Mendesak":
            st.error(f"Mendesak · {teks_sisa}")
        elif tingkat == "Dalam 3 hari":
            st.warning(f"Dalam 3 hari · {teks_sisa}")
        elif tingkat == "Dalam 7 hari":
            st.info(f"Dalam 7 hari · {teks_sisa}")
        else:
            st.write(teks_sisa)

if tugas_tampil == 0:
    pesan_kosong("Tidak ada tugas aktif.")

st.write("")

#QUIZ

st.markdown(
    '<h2 style="text-align: center; font-size: 22px;">QUIZ</h2>',
    unsafe_allow_html=True
)
daftar_kuis = {}

# 1. Kumpulkan waktu mulai dan selesai untuk setiap judul kuis
for i, lines in enumerate(line_kalender):
    if not lines.startswith("SUMMARY:"):
        continue

    judul = lines[8:].strip()
    if not judul.endswith((" opens", " closes")):
        continue

    nama, status = judul.rsplit(" ", 1)
    tanggal = cari_dtstart(line_kalender, i)
    if tanggal is None:
        continue

    baris_kategori = cari_field(line_kalender, i, "CATEGORIES")
    kategori = "Tanpa kategori"
    if baris_kategori:
        kategori = baris_kategori.removeprefix("CATEGORIES:")

    kunci = (kategori, nama)
    if kunci not in daftar_kuis:
        daftar_kuis[kunci] = {}

    daftar_kuis[kunci][status] = tanggal    

# 2. Tampilkan setiap kuis satu kali
kuis_tampil = 0

for (kategori, nama), jadwal in daftar_kuis.items():
    if "closes" in jadwal and sudah_berakhir(jadwal["closes"]):
        continue

    kuis_tampil += 1
    kiri, kanan = st.columns(2)
    kiri.markdown(f"**{nama}**")
    kiri.caption(kategori)

    for status, label in [("opens", "Mulai"), ("closes", "Selesai")]:
        if status in jadwal:
            waktu = format_waktu(jadwal[status])
            kanan.markdown(f"**{label}:** {waktu}", text_alignment="right", width="stretch")

    if "closes" in jadwal:
        jadwal_pengingat.append((npm, "Kuis", nama, kategori, jadwal["closes"]))
        st.write(f"**Sisa waktu:** {sisa_waktu(jadwal['closes'])}")

if kuis_tampil == 0:
    pesan_kosong("Tidak ada kuis aktif.")

if dikirim:
    lokasi_db = Path(__file__).parent / "pengingat.db"

    with sqlite3.connect(lokasi_db) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jadwal (
                npm TEXT NOT NULL,
                jenis TEXT NOT NULL,
                nama TEXT NOT NULL,
                kategori TEXT NOT NULL,
                tanggal TEXT NOT NULL
            )
        """)

        db.execute("DELETE FROM jadwal WHERE npm = ?", (npm,))

        db.executemany("""
            INSERT INTO jadwal (npm, jenis, nama, kategori, tanggal)
            VALUES (?, ?, ?, ?, ?)
        """, jadwal_pengingat)

    st.caption(f"{len(jadwal_pengingat)} jadwal aktif tersimpan untuk pengingat.")

if jadwal_pengingat and st.button("Tes notifikasi dari jadwal saya"):
    # Format tanggal UTC dari SCELE bisa diurutkan untuk mencari tenggat terdekat.
    terdekat = min(jadwal_pengingat, key=lambda item: item[4])
    _, jenis, nama, kategori, tanggal = terdekat

    # notifikasi = Toast()
    # notifikasi.text_fields = [
    #     nama,
    #     f"Sisa waktu: {sisa_waktu(tanggal)}\nTenggat: {format_waktu(tanggal)}",
    # ]

    # WindowsToaster("Panda Ngantuk").show_toast(notifikasi)

if TOAST_AVAILABLE:
    try:
        notifikasi = Toast()
        notifikasi.text_fields = [
            nama,
            f"Sisa waktu: {sisa_waktu(tanggal)}\nTenggat: {format_waktu(tanggal)}",
        ]
        WindowsToaster("Panda Ngantuk").show_toast(notifikasi)
    except Exception:
        pass