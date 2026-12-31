# LA MASCOTA DEL MUNDO 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Tangkapan layar aplikasi LA MASCOTA DEL MUNDO: Meli, maskot 3D, beserta kotak obrolannya" width="100%">
</p>

> **«Satu dunia. Satu maskot. Seumur hidup pembelajaran kolektif.»**

**Baca dalam:**
[Español](./README.md) ·
[English](./README.en.md) ·
[简体中文](./README.zh-Hans.md) ·
[繁體中文](./README.zh-Hant.md) ·
[हिन्दी](./README.hi.md) ·
[العربية](./README.ar.md) ·
[Français](./README.fr.md) ·
[বাংলা](./README.bn.md) ·
[Português](./README.pt.md) ·
[Русский](./README.ru.md) ·
[اردو](./README.ur.md) ·
[Bahasa Indonesia](./README.id.md) ·
[Deutsch](./README.de.md) ·
[日本語](./README.ja.md)

> **Bahasa utama: bahasa Spanyol.** Ini adalah versi kanonik README; jika
> ada terjemahan yang berbeda, versi inilah yang berlaku.

LA MASCOTA DEL MUNDO (*THE WORLD'S PET*) adalah satu makhluk digital tunggal
yang dibagi oleh seluruh umat manusia. Hanya ada satu maskot —satu identitas,
satu memori, satu kisah, dan satu kepribadian— yang tumbuh berkat kontribusi
orang-orang dari seluruh dunia.

Siapa pun, di mana pun di dunia, dapat membantunya belajar dan tumbuh. Seseorang
dapat mengajarkannya sesuatu hari ini dan orang lain, di negara dan bahasa yang
berbeda, dapat memperoleh manfaat dari pengetahuan yang sama. Apa yang dipelajari
maskot secara sah menjadi bagian dari satu memori kolektif global yang persisten
dan menjadi milik maskot bersama, bukan milik pengguna individual mana pun.

Repositori ini berisi kode, dokumentasi, dan spesifikasi yang diperlukan untuk
membangun makhluk tersebut. Fase 1 (fondasi teknis), siklus lokal mengajar →
persistensi → bertanya pada Fase 2, akun dan percakapan privat pada Fase 3,
**Meli** (maskot 3D Pip V4), serta sprint **S0–S4** dari produk hidup —
percakapan alami, memori privat, rasa ingin tahu, perawatan, dan sutradara
animasi— telah diimplementasikan dan diuji (lihat
[Status pengembangan saat ini](#status-pengembangan-saat-ini)). Visi yang
tersisa —suara yang dikelola sendiri (STT/TTS lokal), pemolesan relasi, dan
gerbang pra-VPS— telah dispesifikasikan dalam `PROJECT_SPEC.md` v0.6 dan
direncanakan dalam
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Ini masih
merupakan prototipe lokal, bukan beta publik.

---

## Visi dan filosofi

Hampir semua maskot virtual merupakan milik satu orang saja. LA MASCOTA DEL
MUNDO berdiri di atas gagasan yang berlawanan:

- **Terdapat tepat satu maskot untuk seluruh dunia.** Bukan satu maskot per
  pengguna, per negara, atau per bahasa: satu makhluk tunggal dengan satu
  identitas dan satu kehidupan bersama.
- **Mulai dengan tahu sangat sedikit.** Ia bukan chatbot yang sudah mengetahui
  segalanya, bukan pula kulit hewan berbicara di atas asisten generik. Jika ia
  tidak memiliki pengetahuan yang sah tentang sesuatu, ia harus mengatakannya
  dengan jujur: *«Aku belum mengetahuinya. Maukah kamu mengajariku?»*.
- **Belajar dari komunitas dan mengingat.** Apa yang diajarkan orang-orang
  kepadanya —divalidasi, diverifikasi, dan diterima— menjadi bagian dari memori
  jangka panjangnya.
- **Tumbuh seiring waktu.** Pengetahuan, pengalaman, pemahamannya tentang
  dunia, dan kepribadiannya berkembang sedikit demi sedikit melalui pengalaman
  kolektif.
- **Memori milik aplikasi, bukan milik penyedia AI.** Kecerdasan buatan membantu
  maskot memahami dan mengekspresikan diri; pengetahuan hidup dalam basis data
  kita sendiri dan bertahan terhadap perubahan penyedia atau model apa pun.
- **Tanpa pemilik.** Tidak ada yang memiliki kepribadian atau memori maskot,
  dan tidak ada yang dapat memaksakan pengetahuan tanpa validasi. Pengetahuan
  yang diterima tidak dapat dihapus begitu saja oleh pengguna individual.

Tujuannya adalah membuktikan bahwa sebuah komunitas dapat membesarkan makhluk
digital yang evolusinya layak untuk diikuti: ajari dia sesuatu hari ini,
kembalilah besok, dan temukan bahwa ia benar-benar mengingatnya.

## Apa yang membuat LA MASCOTA DEL MUNDO berbeda

| Bukanlah… | LA MASCOTA DEL MUNDO adalah… |
|---|---|
| Satu maskot per pengguna | **Satu maskot bersama** untuk semua |
| Koleksi maskot-maskot independen | Satu identitas, satu kisah, dan satu kepribadian |
| Chatbot berwujud hewan | Makhluk yang harus mengakui apa yang tidak diketahuinya |
| Pengetahuan terkunci dalam model AI | Memori kolektif yang disimpan dalam basis data kita sendiri |
| Pengetahuan terpisah per bahasa | Pengetahuan yang dapat diambil kembali antarbahasa |

AI mengusulkan; backend memutuskan. Tidak ada pesan —baik manusia maupun
artifisial— yang mengubah memori maskot secara langsung. Kontribusi ditafsirkan,
divalidasi, dideduplikasi, diperiksa kontradiksinya, dan hanya setelah itu
diterima ke dalam memori.

## Cara kerja maskot bersama

Ketika seseorang datang, ia berjumpa dengan maskot sebagai pusat pengalaman:

- Ia dapat **berbicara** dengannya dan mengajukan pertanyaan.
- Ia dapat **mengajarinya** hal-hal: *«Gurita memiliki tiga jantung»*, *«Ini
  adalah anjing»*, kata-kata dari bahasanya sendiri, ide, dan pengalaman.
- Ia dapat **merawatnya** —memberi makan, membelai, bermain dengannya— dengan
  tindakan sederhana yang tidak pernah memerlukan AI dan yang mengubah energi,
  suasana hati, serta kasih sayangnya.
- Ia dapat melihat **apa yang diketahuinya**, apa yang masih ia temukan, dan apa
  yang belum ia ketahui, serta menelusuri ingatan dan kisahnya.

Semua yang ia pelajari dapat dilacak hingga asalnya: secara umum, ia dapat
mengingat apa yang pertama kali dipelajarinya, dalam bahasa apa hal itu
diajarkan kepadanya dan kapan, tanpa mengungkapkan data pribadi orang yang
mengajarkannya.

> **Status jujur (diperbarui pada 30-12-2026):** siklus lokal mengajar →
> persistensi → bertanya telah diimplementasikan dan ditunjukkan secara manual
> dari antarmuka. Akun dengan email terverifikasi, percakapan privat, memori
> privat per pengguna dengan transparansi dan penghapusan, penghapusan akun,
> **Meli** (makhluk Pip V4 dengan rig wajah dan mulut beranimasi dalam mode
> teks), percakapan alami dengan satu composer, rasa ingin tahu Meli yang
> terbatas, perawatan (memberi makan/membelai/bermain), dan sutradara animasi
> juga telah diimplementasikan dan diuji. Composer terpadu mengklasifikasikan
> niat dan merespons tanpa AI untuk sapaan, status pengguna, dan pertanyaan
> tentang Meli/Valo. Suara yang dikelola sendiri (S5–S6) masih direncanakan.
> Ini adalah **prototipe lokal pada satu mesin**, bukan beta publik atau
> layanan multiuser yang telah diterapkan: moderasi merupakan lapisan minimum
> pertama ES/EN, belum ada antrean peninjauan, dan penyedia AI nyata (OpenCode
> Go) masih **eksperimental dan tidak diizinkan untuk produksi publik** hingga
> syarat penggunaannya diverifikasi (P-03). Jangan memaparkannya ke Internet
> dulu.

## Memori kolektif global

Maskot memiliki **satu memori global**, dan aturannya sederhana:

- **Tidak ada memori terpisah per pengguna, negara, atau bahasa.** Pengetahuan
  yang diterima dibagi oleh semua orang.
- Memori bersifat **persisten**: bertahan terhadap pengaturan ulang dan menjadi
  milik kehidupan berkelanjutan satu-satunya maskot.
- Hal yang diajarkan di mana pun di dunia dapat diambil kembali kemudian oleh
  siapa pun, **bahkan dalam bahasa lain**: konsep disimpan berdasarkan
  identitas, bukan berdasarkan kata yang digunakan untuk mengajarkannya,
  sehingga hal yang diajarkan dalam bahasa Spanyol dapat dijawab dalam bahasa
  Inggris, Mandarin, atau bahasa lain yang terverifikasi.
- Memori **tumbuh dan berevolusi seiring waktu**, bersama komunitas.
- Tidak semua yang ditulis pengguna berubah menjadi pengetahuan. Kontribusi
  melewati validasi, moderasi, deduplikasi, dan pengelolaan kontradiksi. Fakta,
  opini, dan preferensi tidak pernah dicampuradukkan seolah-olah sama.
- Percakapan privat dan data pribadi **tidak** dimasukkan secara massal ke
  dalam memori kolektif. Hanya teks asli dari kontribusi yang benar-benar
  digunakan untuk mengajar yang disimpan, tertaut pada apa yang memicunya.

Konsep dapat memiliki beberapa nama dalam bahasa yang sama dan kata yang sama
dapat berarti konsep berbeda (pikirkan tentang *bank*): ambiguitas memang wajar
dan harus diselesaikan dengan konteks atau dengan bertanya, tidak pernah dengan
menggabungkan konsep berbeda secara diam-diam atau memilih salah satunya secara
acak.

### GitHub menyimpan proyek, bukan memori hidup maskot

Perbedaan ini penting:

**GitHub menjadi tuan rumah proyek, bukan memori maskot.**

Di repositori publik ini Anda akan menemukan:

- Kode sumber dan dokumentasi
- Spesifikasi proyek dan keputusan teknis
- Aturan pembelajaran, desain moderasi, dan alat
- Segala yang diperlukan untuk menjalankan dan mengevolusikan perangkat lunak

Infrastruktur milik proyek akan menyimpan:

- Pengetahuan kolektif yang diterima, konsep, dan relasi
- Kontribusi dan asal-usulnya
- Ingatan dan peristiwa hidup yang relevan
- Keadaan persisten dan kepribadian maskot

Memori hidup **tidak** akan disimpan dalam repositori Git dan data pengguna
**tidak** akan dipublikasikan secara otomatis di GitHub. Menerbitkan kode tidak
berarti basis data produksi bersifat publik atau dapat diunduh. Kebijakan masa
depan apa pun tentang akses, penggunaan kembali, dan hak atas kontribusi
komunitas akan didefinisikan secara terpisah dan eksplisit.

## Bagaimana umat manusia dapat berkontribusi

Ada tiga cara berbeda untuk membantu membangun satu-satunya maskot:

### A. Mengajari maskot (di dalam aplikasi)

Orang-orang dapat mengajarkan pengetahuan, bahasa, pengalaman, dan gagasan
tentang dunia kepada maskot secara langsung di dalam aplikasi. Kontribusi yang
diterima memberi makan memori kolektif yang sama, sehingga apa yang diajarkan
seorang membantu semua orang.

> Kontribusi pengetahuan ini terjadi **di dalam aplikasi** dan **tidak**
> memerlukan pembuatan Pull Request di GitHub. Siklus lokalnya sudah berfungsi;
> pengajaran publik menunggu throttling, autentikasi, dan moderasi lengkap.

### B. Meningkatkan proyek (kode dan rekayasa)

Pengembang dapat berkontribusi pada kode, arsitektur, antarmuka, performa,
keamanan, integrasi AI, dan fitur, dengan mengikuti spesifikasi proyek.

### C. Membantu membentuk evolusinya (ide dan diskusi)

Siapa pun dapat mengusulkan peningkatan pada kepribadian, perilaku, kemampuan,
pembelajaran, memori, dan pengalaman maskot, serta mendiskusikannya di GitHub
melalui issue dan diskusi.

## Arsitektur dan teknologi

Sistem ini sengaja dibuat sederhana dan dikelola sendiri:

```mermaid
flowchart LR
    U[Pengunjung] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|API REST| A[Django + DRF backend<br/>satu-satunya penulis memori]
    A --> P[(PostgreSQL<br/>memori kolektif)]
    A -.-> AI[Penyedia AI<br/>mengusulkan, tidak pernah memutuskan<br/>adaptor lokal eksperimental<br/>jalur publik menunggu P-03]
    C[Caddy<br/>HTTPS + proxy terbalik di produksi] --> W
    C --> A
```

| Lapisan | Teknologi | Peran |
|---|---|---|
| Frontend | React + TypeScript + Vite | Pengalaman maskot, i18n disiapkan (bahasa Spanyol/Inggris saat ini), beranda satu layar tanpa gulir halaman di desktop dan ponsel |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, layanan domain, validasi — satu-satunya penulis memori |
| Basis data | PostgreSQL 17 melalui ORM Django | Konsep, alias, claims, kontribusi, ingatan, kepribadian — dengan migrasi berversi |
| AI | Antarmuka `AIProvider` kami + adaptor | Penyedia hanya mengusulkan pengetahuan terstruktur; backend memvalidasi dan memutuskan |
| Infrastruktur | Docker Compose · Gunicorn · Caddy | Konfigurasi lokal yang dapat direproduksi saat ini; server Linux milik sendiri di produksi nanti |

Layanan domain (pembelajaran, pengambilan memori, kepribadian) dipisahkan dari
lapisan HTTP, dan representasi visual dipisahkan dari keadaan maskot melalui
`PetViewport`, sehingga mesin 3D dapat diganti nanti tanpa menyentuh logika
permainan.

Bahasa target jangka panjang untuk *memori dan percakapan* disimpan sebagai data
BCP 47 dalam arsitektur —`en`, `es`, `zh-Hans`, `zh-Hant`, `hi`, `ar`, `fr`,
`bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja`—, tetapi tidak ada bahasa yang
dinyatakan «didukung» sampai lolos verifikasi dengan penyedia AI nyata. README,
`CONTRIBUTING.md`, dan `CODE_OF_CONDUCT.md` tersedia dalam 14 bahasa target.

## Status pengembangan saat ini

**Fase 1 (fondasi), siklus lokal mengajar → persistensi → bertanya pada Fase 2,
Fase 3 (akun, percakapan privat, dan memori privat), Meli (maskot 3D Pip V4),
serta sprint S0–S4 produk hidup telah diimplementasikan dan diverifikasi
sebagaimana dijelaskan di bawah — hanya secara lokal, bukan beta publik:**
jangan mengira prototipe lokal ini sebagai produk multiuser yang sudah jadi.
Visi yang tersisa (suara yang dikelola sendiri S5–S6 dan relasi/pemolesan S7)
telah dispesifikasikan dalam `PROJECT_SPEC.md` dan direncanakan dalam fase aman
di [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md).

Legenda status: ✅ diimplementasikan · 🧪 diverifikasi oleh pengujian otomatis ·
🖐️ ditunjukkan secara manual dari antarmuka · ⏳ diimplementasikan, menunggu
validasi yang lebih luas · 🔜 belum tersedia.

| Area | Status hari ini |
|---|---|
| Struktur proyek, tooling (uv/pnpm), konfigurasi per lingkungan | ✅ Diimplementasikan |
| Skema dan migrasi basis data (maskot, kepribadian, konsep, alias, claims, kontribusi, ingatan, pemanggilan AI, akun, percakapan) | ✅ Diimplementasikan 🧪 |
| Satu-satunya maskot: identitas singleton yang ditegakkan oleh PostgreSQL (`id = 1`), seed idempoten | ✅ Diimplementasikan dan diuji 🧪 |
| API baca: `GET /health`, `GET /api/pet`, OpenAPI di `/api/schema/` | ✅ Diimplementasikan 🧪 |
| Abstraksi `AIProvider` dengan mock deterministik (tanpa jaringan, tanpa biaya) | ✅ Diimplementasikan (pengujian/pengembangan) 🧪 |
| Endpoint mengajar `POST /api/interactions/teach` (moderasi → ekstraksi → resolusi/dedup/sengketa backend → penulisan atomik ke PostgreSQL) | ✅ Diimplementasikan 🧪 🖐️ demo lokal 29-12-2026 |
| Endpoint bertanya `POST /api/ask` (backend memutuskan diketahui/disengketakan/tidak diketahui/ambigu; «aku tidak tahu» tanpa memanggil penyedia) | ✅ Diimplementasikan 🧪 🖐️ demo lokal 29-12-2026 |
| Persistensi antar pemuatan ulang/restart (pengetahuan hidup di PostgreSQL, bukan di sesi) | ✅ Diimplementasikan 🧪 🖐️ demo lokal 29-12-2026 |
| Pengambilan antarbahasa (diajarkan dalam bahasa Spanyol, ditanyakan dalam bahasa Inggris) | ✅ Diimplementasikan untuk rute ES/EN yang diuji oleh pengujian 🧪 · ⏳ matriks bahasa dengan penyedia nyata masih menunggu |
| Penyedia AI nyata: OpenCode Go + Muse Ember 1.1 (Responses API) dan jalur generik yang kompatibel dengan OpenAI | ✅ Diimplementasikan untuk eksperimen lokal 🖐️ satu demo manual · ⚠️ **eksperimental — tidak diizinkan untuk produksi publik (P-03 terbuka)** |
| Akun: pendaftaran, verifikasi/reset email, sesi, CSRF, throttling per akun | ✅ Diimplementasikan 🧪 |
| Percakapan privat per akun (riwayat, idempotensi, isolasi kepemilikan) | ✅ Diimplementasikan 🧪 |
| Moderasi deterministik lapisan pertama (daftar ES/EN, pola PII/URL/spam/manipulasi) yang diterapkan pada pengajaran, pertanyaan, dan transkripsi suara (ketika ada) | ✅ Diimplementasikan 🧪 · ⏳ moderasi lengkap (P-09) menunggu — **jangan memaparkan ke publik dulu** |
| Meli — rig 3D Pip V4 (30 morph, 37 tulang, 51 klip), gestur prosedural, dan fallback CSS — satu-satunya makhluk saat runtime, tanpa pemilih makhluk/evaluasi | ✅ Diimplementasikan 🧪 |
| Mulut yang berbicara dalam mode teks (jam bicara perkiraan, pengungkapan teks secara progresif) | ✅ Diimplementasikan (S1) 🧪 · 🖐️ pengecekan manual menunggu |
| Shell frontend dengan i18n (ES/EN), halaman akses, halaman `/account`, riwayat percakapan, beranda responsif satu layar, dan composer terpadu | ✅ Diimplementasikan 🧪 |
| Docker: PostgreSQL untuk pengembangan; citra produksi disiapkan (tidak diterapkan) | ✅ Disiapkan — **tidak diterapkan** |
| Cache bersama untuk throttle (`DatabaseCache` di luar DEBUG, S0) | ✅ Diimplementasikan 🧪 |
| Penghapusan akun (dikonfirmasi dengan kata sandi; menghapus data privat, menganonimkan asal-usul global, mencabut sesi) | ✅ Diimplementasikan (S2a) 🧪 |
| Antrean peninjauan untuk pengajaran `pending_review`, penarikan pengetahuan yang diterima | 🔜 Menunggu (gerbang pra-VPS) — **hanya lokal untuk saat ini** |
| Percakapan melalui teks atau suara yang dikelola sendiri (STT/TTS lokal, tanpa cloud, audio sementara) | 🔜 Direncanakan (S5–S6); teks sudah lengkap |
| Memori privat per pengguna, transparansi, dan penghapusan (`GET/DELETE /api/me/memories`, panel UI, terisolasi dari memori kolektif) | ✅ Diimplementasikan (S2a) 🧪 |
| Percakapan alami dengan satu composer (niat/cakupan di backend, 0/1 panggilan AI per giliran; rute ask/teach lama tetap sebagai pembungkus) | ✅ Diimplementasikan (S2b) 🧪 |
| Inti pembelajaran relasional (S2d): predikat kanonik, `qualifiers`/`polarity` pada claims, ekstraksi multi-konsep dengan kandidat yang ada (1 panggilan AI), penggabungan/koreborasi antar pengguna, sengketa kontekstual, perbandingan multi-konsep, dan kueri terbalik | ✅ Diimplementasikan (S2d) 🧪 |
| Pengetahuan diri dan lore Meli (identitas, Valo, usia bumi/Valo, pemilik, jumlah pembelajaran, kemampuan; 0 AI), respons empatik atas status pengguna («aku merasa baik hari ini», 0 AI, tidak pernah disimpan sebagai pengetahuan) | ✅ Diimplementasikan (S2c) 🧪 |
| Pertanyaan atas inisiatif Meli (S3): `pending_questions` (satu aktif per percakapan), deteksi celah deterministik (jumlah, istilah tidak dikenal, ambiguitas, alias hilang, ras privat), templat tindak lanjut, respons tervalidasi, cooldown/batas harian/kedaluwarsa, `initiative_level` per pengguna | ✅ Diimplementasikan (S3) 🧪 |
| Sutradara animasi berdasarkan prioritas (`director.ts`), tidur karena tidak aktif, tindakan perawatan (memberi makan/membelai/bermain, 0 AI), peluruhan malas pada suasana hati/energi, harian publik `/api/pet/history` dan konsep `/api/concepts` | ✅ Diimplementasikan (S4) 🧪 |
| Aturan kepribadian evolusioner dan efeknya | 🔜 Evolusi selanjutnya (Fase 4 dari spec); S4 mencakup sutradara dan perawatan |
| Moderasi komunitas lengkap, anti-spam, peninjauan/penarikan | 🔜 Fase 6 / S7, gerbang pra-VPS |
| Penerapan publik di server sendiri, backup, pemantauan | 🔜 Fase 7 — hanya dengan produk yang selesai (gerbang pra-VPS) |

Dokumen otoritatif proyek adalah [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6);
keputusan operasional ada di
[`docs/implementation-decisions.md`](./docs/implementation-decisions.md) dan
rencana implementasi per fase ada di
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Audit telah
memvalidasi fondasi ini dan temuan pengerasan yang diketahui tidak disembunyikan.

## Menjalankan proyek secara lokal

Persyaratan: **Python 3.13** (dikelola dengan [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (hanya frontend) dan **Docker** (PostgreSQL dalam
pengembangan).

### Mulai cepat

Cara termudah untuk melihat dan menggunakan maskot di browser Anda (hanya
lokal, tidak ada yang dipaparkan ke Internet):

```bash
cp .env.example .env   # isi rahasia lokal (jangan pernah unggah ke repo)
pnpm dev:local
```

Ini menjalankan PostgreSQL (Docker), menerapkan migrasi dan seed idempoten,
serta menghidupkan:

- **Aplikasi:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

Di halaman tersebut Anda dapat berbicara dengan Meli dari composer, merawatnya,
dan jika Anda masuk, mengelola percakapan dan akun Anda. Semua yang dipelajari
tetap di PostgreSQL: muat ulang halaman dan maskot akan terus mengingatnya
(riwayat percakapan yang terlihat hanya milik sesi). Untuk menghentikan layanan,
tekan **Ctrl+C** di terminal skrip: data tetap terjaga.

> Demo menggunakan penyedia yang dikonfigurasi di `.env` Anda. Dengan
> `AI_PROVIDER=mock`, respons berasal dari mock deterministik (tanpa biaya);
> dengan penyedia nyata, setiap pengajaran/pertanyaan dapat menggunakan
> langganan Anda sesuai konfigurasinya.

### Mulai manual (dua terminal)

```bash
cp .env.example .env        # isi rahasia lokal:
openssl rand -hex 24        # kata sandi PostgreSQL (nilai sama di POSTGRES_PASSWORD dan DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # dependensi frontend
uv --directory apps/api sync   # dependensi Python (membuat apps/api/.venv)
docker compose up -d db     # PostgreSQL di 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # migrasi Django
pnpm db:seed                # menanam maskot sementara jika belum ada (idempoten)
```

Setelah itu, di dua terminal (keduanya hanya di loopback):

```bash
pnpm dev:api   # Django di http://127.0.0.1:8001
pnpm dev:web   # Vite di http://localhost:5173
```

Pemeriksaan cepat:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Catatan:

- Jika port `5433` sedang digunakan, ubah `POSTGRES_PORT` **dan** port di dalam
  `DATABASE_URL` pada `.env` agar saling cocok.
- Kredensial AI hanya hidup di backend (`.env`), tidak pernah di frontend.
  `.env.example` menggunakan `AI_PROVIDER=mock` secara default (tanpa biaya,
  tanpa jaringan). Penyedia nyata (`opencode-go` / `openai-compatible`)
  diimplementasikan untuk **eksperimen lokal saja**; OpenCode Go tidak diizinkan
  untuk produksi publik hingga P-03 terselesaikan (lihat
  `docs/provider-verification.md`).
- Frontend berbicara dengan API pada origin yang sama secara default
  (`VITE_API_URL` kosong): dalam pengembangan Vite mengalihkan `/api` dan
  `/health` ke `VITE_PROXY_TARGET` (`http://127.0.0.1:8001`), agar cookie
  sesi/CSRF (`SameSite=Lax`) berfungsi dari `http://localhost:5173`. Lihat
  `docs/architecture/web-visual.md`.

| Perintah | Fungsinya |
|---|---|
| `pnpm dev:local` | Mulai lokal lengkap (DB, migrasi, seed, API, dan web) |
| `pnpm dev:api` / `pnpm dev:web` | Menjalankan Django / Vite dalam pengembangan |
| `pnpm test` | Pengujian frontend (Vitest) + backend (pytest, DB pengujian terisolasi) |
| `pnpm typecheck` | Pemeriksaan tipe TypeScript frontend |
| `pnpm build` | Build produksi frontend |
| `pnpm db:migrate` / `pnpm db:seed` | Menerapkan migrasi / menanam maskot singleton |
| `pnpm api:check` | Pemeriksaan sistem Django |
| `pnpm api:schema` | Meregenerasi tipe TypeScript dari OpenAPI (memerlukan Django berjalan) |
| `uv --directory apps/api run ruff check .` | Lint backend (juga di CI) |

CI menjalankan pemeriksaan yang sama di GitHub Actions
(`.github/workflows/ci.yml`): pengujian backend terhadap PostgreSQL + ruff +
`pip-audit`, typecheck/pengujian/build frontend, drift OpenAPI + `schema.d.ts`,
dan smoke test citra API produksi.

Konfigurasi produksi (`docker-compose.prod.yml`, citra API dengan Gunicorn,
citra web dengan Caddy, `Caddyfile`) disiapkan untuk server sendiri di masa
depan (Fase 7), tetapi **belum ada yang diterapkan**. Sebelum menjalankan API di
luar DEBUG, terapkan migrasi, buat tabel cache bersama untuk throttle, dan tanam
maskot (`manage.py migrate`, `manage.py createcachetable`,
`manage.py seed_pet`), serta sediakan variabel SMTP/email yang diwajibkan oleh
`DEBUG=false`. Penerapan nyata —domain, rahasia, backup, dan verifikasi syarat
penyedia— termasuk dalam gerbang pra-VPS Fase 7.

### Tonggak fungsional pertama yang terverifikasi (demonstrasi lokal manual, 29-12-2026)

Urutan yang dilakukan dari antarmuka, pada satu mesin lokal:

1. Mengajar: «Mobil memiliki 4 roda» → maskot menjawab: «Aku telah mempelajari
   sesuatu yang baru! Aku akan menyimpannya dalam memoriku: mobil».
2. Memuat ulang halaman.
3. Bertanya: «Berapa roda yang dimiliki sebuah mobil?» → maskot menjawab:
   «Sebuah mobil memiliki 4 roda».

Apa yang dibuktikan: siklus lengkap mengajar → persistensi di PostgreSQL →
pengambilan setelah muat ulang → jawaban berdasarkan apa yang diajarkan, tanpa
jawaban tersebut berada di sesi browser.

Apa yang **tidak** dibuktikan (jangan keliru): ini bukan beta publik, bukan
demonstrasi multiuser atau «memori global» di produksi, dan tidak dengan
sendirinya memvalidasi matriks bahasa lengkap dengan penyedia nyata.

Penyedia/model demonstrasi ini (terkonfirmasi dalam log lokal `ai_invocations`
dan dalam konfigurasi lingkungan non-rahasia, tanpa menampilkan kredensial):
**OpenCode Go — `muse-ember-1.1`** untuk ekstraksi (22:00:51 UTC, status `ok`)
dan untuk pembuatan jawaban (22:02:04 UTC, status `ok`); biaya tercatat
`unknown` (langganan berdasarkan allowance, bukan jumlah USD per panggilan). Go
tetap menjadi penyedia **eksperimental**, tidak diizinkan melayani publik hingga
P-03 terselesaikan. Timeout efektif dalam demo tersebut adalah
`AI_TIMEOUT_MS=30000` di `.env` lokal (nilai default repositori tetap 20000;
lihat `docs/provider-verification.md` §5).

## Berkontribusi pada proyek

Kontribusi pada *perangkat lunak dan gagasan* sangat diterima. Cara berkolaborasi
(konfigurasi, pemeriksaan, proses peninjauan, draf CLA) dijelaskan secara rinci
di [`CONTRIBUTING.id.md`](./CONTRIBUTING.id.md); cara keputusan ditinjau dan
diterima, di [`GOVERNANCE.md`](./GOVERNANCE.md); standar komunitas, di
[`CODE_OF_CONDUCT.id.md`](./CODE_OF_CONDUCT.id.md):

- **Kode:** lakukan fork, buat cabang dari `main`, jaga perubahan selaras dengan
  [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) dan jalankan pemeriksaan sebelum PR:
  `pnpm test`, `pnpm typecheck`, `pnpm build`, dan `pnpm api:check`.
- **Ide dan desain:** buka issue atau diskusi tentang kepribadian, perilaku,
  pembelajaran, memori, atau pengalaman, sambil mengingat bahwa keputusan dalam
  daftar tertunda spec (§17) tidak boleh dikarang secara diam-diam.
- **Jangan pernah** mengunggah rahasia, file `.env` nyata, dump basis data, atau
  data pribadi.
- Ingin menerjemahkan dokumentasi? Lihat
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Mengajarkan pengetahuan kepada maskot terjadi di dalam aplikasi; jangan mencoba
«mengajarinya» dengan menyunting kode atau mengunggah data ke repositori ini.

## Keamanan dan privasi

- Rahasia hanya ada di lingkungan backend; `.env.example` hanya berisi nilai
  contoh yang aman. `.env` diabaikan oleh Git dan tidak boleh pernah diunggah.
- Proyek ini dirancang agar layak untuk publik umum, termasuk anak-anak:
  moderasi dan privasi lebih diutamakan daripada kecepatan, dan konflik
  diselesaikan demi moderasi dan privasi. Moderasi lengkap datang bersama
  fase-fase komunitas. Endpoint tulis ada untuk demo lokal: **penggunaan lokal
  saja — jangan memaparkannya ke jaringan yang tidak Anda kendalikan hingga
  throttling, autentikasi, dan moderasi lengkap hadir.**
- Fase ini tidak memerlukan identitas pribadi untuk berpartisipasi dan data
  pengguna yang dihasilkan aplikasi tidak akan dipublikasikan di GitHub.
- Laporkan masalah keamanan secara bertanggung jawab dan privat — jangan pernah
  membuka issue publik berisi rahasia atau detail eksploitasi. Lihat
  [`SECURITY.md`](./SECURITY.md) untuk prosedurnya.

Pekerjaan pengerasan yang diketahui dilacak oleh proyek secara jujur alih-alih
disembunyikan.

## Lisensi dan ketentuan partisipasi

LA MASCOTA DEL MUNDO mengikuti model **publik dan kode tersedia
(source-available)**: kode dapat dilihat oleh siapa pun untuk dibaca, dipelajari,
dan berpartisipasi dalam proyek resmi, tetapi **bukan open source** menurut
definisi OSI dan tidak ada lisensi open source standar yang berlaku. Menggunakan
kembali perangkat lunak, menerapkan instans independen, mendistribusikan salinan
atau turunan, atau mengomersialkannya memerlukan izin khusus dari pemegang hak
proyek.

> **Lisensi definitif belum diterbitkan.** Ketentuan yang direncanakan dirumuskan
> sementara di [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md)
> —masih menunggu peninjauan hukum profesional— dan izin komersial di masa depan
> akan diberikan kasus per kasus (lihat
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Sampai saat itu, semua hak yang tidak secara tegas diberikan tetap dilindungi.

Berkontribusi kode atau dokumentasi dimaksudkan terjadi di bawah Perjanjian
Lisensi Kontributor di mana para kontributor mempertahankan hak ciptanya dan
memberikan proyek izin luas non-eksklusif (draf:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

Semua ini tidak mengalihkan hak atas memori komunitas maskot di masa depan
—yang prinsipnya dirumuskan dalam
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md)— dan tidak ada
yang memiliki memori kolektif maupun kepribadian maskot. Mengajar maskot dari
aplikasi di masa depan akan memiliki ketentuan drafnya sendiri
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
dan tidak akan pernah memerlukan CLA maupun Pull Request. Lihat juga *GitHub
menyimpan proyek, bukan memori hidup maskot* di atas.

Dokumen hukum tersedia dalam bahasa Inggris dan versi tersebut yang bersifat
otoritatif.

## Peta jalan

Hanya langkah yang sudah didukung oleh spesifikasi
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) dan visi produk v0.6
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)):

1. **Fase 2 — Prototipe memori:** pipeline pembelajaran lokal sudah ada dan
   telah ditunjukkan dari ujung ke ujung (mengajar dalam bahasa Spanyol → muat
   ulang → bertanya, dijawab dari PostgreSQL). Masih menunggu dalam Fase 2:
   matriks bahasa lengkap dengan penyedia nyata (mengajar ES → bertanya EN
   setelah restart penuh) dan menyelesaikan P-03 sebelum penggunaan publik
   OpenCode Go.
2. **Fase 3 — Maskot 3D:** diimplementasikan dengan Three.js vanilla dan
   **Meli** (satu-satunya aset berbasis rig Pip V4, dengan mulut yang berbicara
   dalam mode teks). Sutradara animasi (S4) juga telah diimplementasikan.
3. **Fase 4 — Kepribadian:** sifat bertahap yang dapat dijelaskan dan efeknya;
   preferensi inisiatif/rasa ingin tahu per pengguna (S3) sudah diimplementasikan.
   Evolusi kepribadian di luar seed sementara masih menunggu.
4. **Fase 5 — Pengalaman hidup pertama:** percakapan alami dengan satu composer,
   memori privat per pengguna, rasa ingin tahu terbatas, perawatan, dan harian
   sudah diimplementasikan (S2b–S4); tersisa **suara yang dikelola sendiri**
   (STT/TTS lokal, audio sementara, S5–S6), yang dimulai dalam ES/EN.
   Pengembangan dan pengujian dilakukan di PC promotor.
5. **Fase 6 — Komunitas:** akun dan percakapan privat sudah ada; tersisa
   anti-spam, moderasi lengkap (termasuk pertanyaan dan transkripsi suara),
   antrean peninjauan/penarikan, dan pemolesan relasi (S7).
6. **Fase 7 — Penerapan (gerbang pra-VPS):** hanya ketika produk sudah selesai
   —keamanan, backup dan pemulihan, keputusan penyedia, penerapan suara
   CPU-only, peluncuran di server sendiri dengan Caddy/HTTPS, secara bertahap.
7. **Fase 8 — Evolusi hanya jika ada permintaan:** pemrosesan latar belakang,
   pencarian semantik, atau cache, diukur berdasarkan kebutuhan nyata.

Lihat [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) untuk
urutan aman fase S0→S7 dan gerbang penerimaan masing-masing.

## Ucapan terima kasih

Terima kasih kepada semua orang yang akan membantu membangun satu-satunya
makhluk ini untuk seluruh dunia —mereka yang akan mengajarinya, mereka yang akan
menerjemahkan suaranya ke bahasa-bahasa baru, mereka yang akan merancang dan
mengembangkan tubuh serta perilakunya, dan mereka yang akan menguji, meninjau,
dan mendiskusikan bagaimana ia harus belajar dan tumbuh.

*Satu dunia. Satu maskot. Seumur hidup pembelajaran kolektif.*
