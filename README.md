# Panda Ngantuk - Dashboard Pengingat & Sinkronisasi Tenggat SCELE

Panda Ngantuk adalah web berbasis Python dan Streamlit yang dirancang untuk membantu mahasiswa Fakultas Ilmu Komputer Universitas Indonesia (Fasilkom UI) menghimpun, menyaring, dan memprioritaskan jadwal tugas serta kuis dari kalender SCELE secara terpusat

#Latar Belakang Masalah

Dalam satu semester, mahasiswa umumnya mengikuti beberapa mata kuliah dengan sumber informasi, pengumuman, dan tenggat tugas yang tersebar di berbagai halaman atau kanal yang berbeda. Pengecekan satu per satu secara manual kurang efisien dan rawan membuat tenggat yang berdekatan baru disadari saat waktu sudah mepet. Program ini hadir untuk menyatukan seluruh jadwal aktif ke dalam satu dasbor terpusat lengkap dengan indikator tingkat urgensi dan hitung mundur waktu nyata.

#Fitur Utama & Nilai Tambah

- Deteksi Prodi & Kelas Otomatis via PDF: Mengekstrak tabel daftar peserta mata kuliah (`IK.pdf`, `SI.pdf`, `AI.pdf`) berdasarkan NPM untuk mengenali program studi dan kelas mahasiswa secara otomatis.
- Filter Tugas Sesuai Kelas: Menyaring tugas khusus kelas tertentu (misalnya label `[Kelas G]` atau `(KELAS E)`) sehingga mahasiswa hanya melihat tugas yang relevan dengan kelasnya.
- Sinkronisasi Kalender SCELE (iCalendar / `.ics`): Mengambil data jadwal langsung dari tautan *Get calendar URL* SCELE Fasilkom UI serta mengonversi zona waktu UTC ke WIB.
- Klasifikasi Tingkat Urgensi Otomatis: Mengelompokkan tugas dan kuis aktif ke dalam kategori prioritas (Mendesak, Dalam 3 hari, Dalam 7 hari) beserta hitung mundur sisa waktu hingga menit.
- Penyimpanan Lokal Persisten:Menyimpan tautan kalender pengguna dan rekap jadwal aktif menggunakan basis data SQLite (`pengingat.db`) agar sinkronisasi berikutnya lebih praktis.
- Notifikasi Desktop (Windows Toast): Mendukung pengiriman notifikasi pop-up desktop Windows untuk pengingat tenggat terdekat.

# Teknologi & Pustaka di Luar Materi Kelas

Program ini menerapkan beberapa pustaka eksternal dan konsep pengembangan di luar materi dasar kelas:

- `streamlit`: framework antarmuka web interaktif berbasis Python.
- `pdfplumber`: Ekstraksi data tabular dari dokumen PDF daftar kelas mahasiswa.
- `sqlite3`: Manajemen basis data relasional lokal untuk menyimpan konfigurasi URL kalender dan daftar pengingat.
- `urllib` & Parsing Format `.ics`: Pengambilan data kalender jarak jauh melalui protokol HTTPS dan pengolahan format standar.
- `re` (Regular Expression): Pencocokan pola label kelas pada judul tugas dan data kelas PDF.
- `windows-toasts`': Integrasi notifikasi sistem operasi Windows.

# Struktur Repository

- data/                  # Folder berisi file PDF daftar kelas (IK.pdf, SI.pdf, AI.pdf)
- App.py                 # Kode utama aplikasi Streamlit & logika pemrosesan jadwal
- pengingat.db           # Database SQLite lokal (otomatis dibuat saat aplikasi berjalan)
- requirements.txt       # Daftar dependensi Python yang diperlukan
- .gitignore             # Daftar file/folder yang dikecualikan dari pelacakan Git
- README.md              # Dokumentasi proyek
