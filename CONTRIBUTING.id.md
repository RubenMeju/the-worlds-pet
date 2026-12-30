# Berkontribusi pada LA MASCOTA DEL MUNDO

**Baca dalam:**
[Español](./CONTRIBUTING.md) ·
[English](./CONTRIBUTING.en.md) ·
[简体中文](./CONTRIBUTING.zh-Hans.md) ·
[繁體中文](./CONTRIBUTING.zh-Hant.md) ·
[हिन्दी](./CONTRIBUTING.hi.md) ·
[العربية](./CONTRIBUTING.ar.md) ·
[Français](./CONTRIBUTING.fr.md) ·
[বাংলা](./CONTRIBUTING.bn.md) ·
[Português](./CONTRIBUTING.pt.md) ·
[Русский](./CONTRIBUTING.ru.md) ·
[اردو](./CONTRIBUTING.ur.md) ·
[Bahasa Indonesia](./CONTRIBUTING.id.md) ·
[Deutsch](./CONTRIBUTING.de.md) ·
[日本語](./CONTRIBUTING.ja.md)

> **Bahasa utama: bahasa Spanyol.** Ini adalah versi kanonik; jika ada
> terjemahan yang berbeda, versi inilah yang berlaku.

Terima kasih telah membantu membangun satu-satunya maskot yang dibagi oleh
seluruh dunia.

Ada dua cara independen untuk berpartisipasi — jangan mencampur keduanya:

- **Mengajari maskot** terjadi *di dalam aplikasi*, bukan di GitHub. Tidak
  memerlukan akun GitHub maupun Pull Request. Prototipe lokal sudah memungkinkan
  percakapan, pengajaran, dan perawatan; pengajaran publik menunggu throttling,
  autentikasi, dan moderasi lengkap.
- **Meningkatkan proyek** (kode, dokumentasi, ide) terjadi di sini, di GitHub.
  Panduan ini hanya mencakup jalur tersebut.

## Sebelum memulai

1. Baca [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — ini adalah dokumen
   fondasi. Prinsipnya (§3), teknologi yang disepakati (§4), dan aturan
   pengembangan (§18) tidak diubah secara sepihak; pertanyaan yang masih
   tertunda ada di §17 dan tidak boleh dikarang secara diam-diam.
2. Baca [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   untuk keputusan operasional (versi, tooling, struktur).
3. Lihat status saat ini secara jujur dalam tabel
   [`README.id.md`](./README.id.md): fase S0–S4 (akun, percakapan alami, memori
   privat, rasa ingin tahu, perawatan, sutradara animasi) telah diimplementasikan
   dan diuji secara lokal; suara yang dikelola sendiri (S5–S6), moderasi lengkap,
   dan penerapan masih menunggu.

## Konfigurasi lokal

Persyaratan: **Python 3.13** melalui [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm** dan **Docker** (PostgreSQL dalam pengembangan).

Mulai cepat (menjalankan basis data, migrasi, seed, API, dan web):

```bash
cp .env.example .env        # isi POSTGRES_PASSWORD, DJANGO_SECRET_KEY dan DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

Atau mulai manual:

```bash
openssl rand -hex 24        # kata sandi lokal PostgreSQL (nilai sama di kedua variabel)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # menanam maskot sementara (idempoten)
pnpm dev:api                # terminal 1: Django di 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite di localhost:5173
```

Catatan:

- Kredensial AI hanya hidup di `.env` backend, tidak pernah di frontend.
  `AI_PROVIDER=mock` adalah nilai default (deterministik, tanpa jaringan, tanpa
  biaya). Penyedia nyata hanya untuk eksperimen lokal (P-03).
- Jika port `5433` sedang digunakan, ubah `POSTGRES_PORT` dan port di
  `DATABASE_URL` secara bersamaan.

## Melakukan perubahan

1. Lakukan fork pada repositori dan buat cabang tematik dari `main`.
2. Jaga perubahan tetap selaras dengan kode di sekitarnya dan dengan spec:
   - Backend: model/layanan (domain) dipisahkan dari tampilan DRF; backend
     adalah satu-satunya penulis memori; lapisan AI
     (`apps/api/worldpet/ai.py`) tidak boleh mengakses basis data atau
     menetapkan identitas persisten.
   - Frontend: keadaan mengalir dari backend ke props `PetViewport`; lapisan
     render harus tetap independen dari logika domain.
   - Maskot selalu dialamatkan **berdasarkan identitas tetapnya (`id = 1`)** —
     tidak pernah «maskot pertama» (`first()`/`LIMIT 1` dilarang menurut desain).
3. Tambahkan atau perbarui pengujian untuk perubahan perilaku.
4. Jalankan pemeriksaan sebelum membuka pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, DB pengujian terisolasi)
   pnpm typecheck     # TypeScript
   pnpm build         # build produksi frontend
   pnpm api:check     # pemeriksaan sistem Django
   ```

5. Buka pull request dengan deskripsi yang jelas tentang *apa* dan *mengapa*.
   Pemelihara meninjau; tidak ada yang digabungkan tanpa peninjauan.

## Perjanjian Lisensi Kontributor

Kontribusi kode dan dokumentasi dimaksudkan dilakukan di bawah Perjanjian
Lisensi Kontributor proyek: Anda mempertahankan hak cipta Anda dan memberikan
kepada proyek izin yang diperlukan untuk menggunakan, mengubah, memasukkan,
memelihara, dan mengeksploitasi secara komersial kontribusi yang diterima. Teks
saat ini adalah **draf konseptual** yang menunggu peninjauan hukum profesional:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Sampai teks definitif CLA dan mekanisme penerimaan diterbitkan, kontribusi
dikelola kasus per kasus oleh pemelihara — jangan menganggap draf sebagai
sesuatu yang telah ditandatangani dan jangan mengirimkan karya yang haknya tidak
Anda miliki.

## Ide, bug, dan diskusi

Buka issue untuk bug, usulan, dan pertanyaan tentang perilaku, kepribadian,
pembelajaran, memori, arsitektur, atau evolusi. Ide-ide umum yang Anda bagikan
dalam sebuah issue tidak menjadi milik eksklusif siapa pun dan tidak mewajibkan
proyek untuk mengimplementasikannya.

## Aturan tegas

- **Jangan pernah** mengunggah rahasia, `.env` nyata, dump/backup basis data,
  atau data pribadi. `.env.example` hanya berisi nilai contoh yang aman.
- Jangan mempresentasikan proyek sebagai open source OSI atau menggunakan
  kembali kodenya di luar [ketentuan penggunaan kode](./docs/legal/CODE_USE_TERMS.md).
- Jangan menyatakan bahwa keputusan tertunda dalam spec (daftar di
  `PROJECT_SPEC.md` §17) telah terselesaikan dalam kode, dokumentasi, atau
  komentar.
- Ikuti [Kode Etik](./CODE_OF_CONDUCT.id.md); laporkan masalah keamanan melalui
  [`SECURITY.md`](./SECURITY.md), tidak pernah di issue publik.
- Jika Anda menerjemahkan dokumentasi, ikuti
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) dan
  pertahankan tautan internal serta perintah tetap utuh.

## Tata kelola

Cara keputusan ditinjau dan diterima dijelaskan dalam
[`GOVERNANCE.md`](./GOVERNANCE.md) (model sementara pemelihara tunggal).
