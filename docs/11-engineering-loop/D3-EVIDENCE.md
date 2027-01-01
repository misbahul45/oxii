# D3 · Layanan bisnis dan administrasi

Ke-19 tugas aktif D3 masuk peninjauan. Dua tugas pemilihan workspace tetap pensiun. Antarmuka mengikuti pola navigasi dan kartu pada Figma OXII 128:20547. Perilaku mengikuti spesifikasi fitur dan model ADMIN/USER.

| Fitur | Tugas | Perintah | Hasil yang diperiksa |
|---|---|---|---|
| FG-25 | TASK-MED-001 | `POST /api/v1/multimodal/requests` | mengunggah foto nota |
| FG-25 | TASK-MED-002 | `POST /api/v1/documents/{document_id}/corrections` | memperbaiki hasil ekstraksi nota sebelum konfirmasi |
| FG-31 | TASK-INT-001 | `POST /api/v1/integrations/requests` | mengizinkan koneksi baca katalog |
| FG-31 | TASK-INT-002 | `POST /api/v1/integrations/{integration_id}/disconnect` | memutus koneksi penyedia eksternal |
| FG-32 | TASK-SYN-001 | `POST /api/v1/import-sync/requests` | memeriksa baris impor SKU |
| FG-32 | TASK-SYN-002 | `POST /api/v1/imports/{import_id}/confirm` | mengonfirmasi impor sebagian setelah pratinjau |
| FG-37 | TASK-BIL-001 | `POST /api/v1/billing/requests` | memeriksa konsumsi kuota bulanan |
| FG-37 | TASK-BIL-002 | `POST /api/v1/billing/limits` | menangani kuota paket yang telah tercapai |
| FG-37 | TASK-PLN-001 | `POST /api/v1/plans` | Kelola paket dan hak fitur |
| FG-37 | TASK-SUB-001 | `POST /api/v1/subscriptions` | Terapkan siklus langganan |
| FG-37 | TASK-PAY-001 | `POST /api/v1/payments` | Verifikasi checkout dan faktur |
| FG-37 | TASK-MTR-001 | `POST /api/v1/usage` | Reservasi dan pencatatan kuota |
| FG-38 | TASK-SUP-001 | `POST /api/v1/support/requests` | membuka tiket dengan kode insiden |
| FG-38 | TASK-SUP-002 | `POST /api/v1/support/tickets/{ticket_id}/redactions` | menyunting rahasia dari tiket dukungan |
| FG-38 | TASK-TKT-001 | `POST /api/v1/tickets` | Balas tiket USER sebagai ADMIN |
| FG-39 | TASK-ADM-001 | `POST /api/v1/administration/requests` | meninjau permintaan akses dukungan terbatas |
| FG-39 | TASK-ADM-002 | `POST /api/v1/admin/support-grants/{grant_id}/revoke` | mencabut akses dukungan sementara |
| FG-39 | TASK-ACC-001 | `POST /api/v1/accounts` | Navigasi ADMIN dan pengelolaan akun |
| FG-39 | TASK-ADJ-001 | `POST /api/v1/adjustments` | Koreksi langganan dan audit administratif |

## Batas implementasi

- FG-25 membaca PNG atau JPEG hingga 4 MiB dan 16 megapiksel menggunakan Tesseract lokal. Nilai keyakinan di bawah 65 ditolak. Total dalam rupiah bulat. Foto tidak disimpan sebagai transaksi. Koreksi memerlukan versi terbaru.
- FG-31 menyimpan otorisasi koneksi baca katalog. Penyedia yang meminta tulis tidak memperoleh izin. Sinkronisasi API marketplace dan OAuth eksternal belum diuji dengan akun penyedia nyata.
- FG-32 memisahkan baris valid dari konflik SKU sebelum konfirmasi. Pengguna meninjau hasil lewat riwayat impor.
- FG-37 memisahkan checkout dari konfirmasi pembayaran. Hanya callback bertanda tangan yang dapat mengubah status pembayaran. Tidak ada transaksi uang nyata dalam pengujian.
- FG-38 dan FG-39 membatasi ADMIN pada tiket yang disetujui pemilik, operator, bisnis dan masa berlaku akses. Daftar dan jumlah tiket memakai batas yang sama. Perubahan akun dan koreksi langganan menyimpan jejak audit.
- Rute POST `/accounts` membutuhkan parameter kueri `user_id` dan `action` (suspend atau restore). POST `/tickets` menggunakan `ticket_id`. Kedua rute memakai prefix `/api/v1` dan perintah ADMIN yang sama dengan rute per sumber daya.

## Verifikasi lokal

PostgreSQL lokal memakai revisi gabungan d30000000001, d337ac110001 dan d338ac110001 hingga d339ac110001. Sebelum rilis periksa kembali head Alembic dan dukungan pustaka native OCR di runtime tujuan.

Uji akses dan isolasi di `test_d3_access.py` serta `test_platform_separation.py` mencakup 19 perintah, pemisahan peran dan dua tiket pada bisnis yang sama. Playwright menguji USER dan ADMIN pada `platform-access.spec.ts` serta pemindaian dan koreksi pada `receipts.spec.ts`.

Satu VU k6 selama satu menit dengan `tests/k6/business-services.js` menghasilkan 240 pemeriksaan baca yang lulus pada sepuluh endpoint. Ini pengujian lokal dengan fixture terpisah. Angka tersebut tidak mengukur kapasitas produksi.

## Kompatibilitas dan hasil pemeriksaan

Permintaan lama dengan `workspace_slug` untuk notifikasi, persetujuan dan kebijakan diteruskan ke rute `/api/v1/workspace/...` setelah pemeriksaan batas badan permintaan. Klien tanpa parameter itu menggunakan skema baru di rute kanonik. Kedua jalur tetap memeriksa sesi dan hak akses. Ekspor FastAPI dan klien Orval sinkron pada 189 path.

- 48 pengujian regresi rute, aturan persetujuan, kebijakan, notifikasi, bisnis dan fondasi PostgreSQL lulus. Database lokal memuat 27 tabel dengan RLS dan 27 kebijakan setelah kedua cabang migrasi digabung.
- 18 pengujian akses platform, dukungan dan administrasi lulus. Enam pengujian integrasi pembayaran memakai tanda tangan uji lokal.
- Enam skenario Playwright lulus di Docker dengan akun lokal terpisah. Cakupannya meliputi impor parsial, dua arah isolasi navigasi, batas kuota, koreksi nota dan penyuntingan tiket.
- Smoke lokal mencakup login, penyelesaian job dan event. Tes ini tidak membuktikan ketersediaan penyedia AI, checkout eksternal atau Vercel produksi.

Konfigurasi pembayaran server menggunakan `PAYMENTS_PROVIDER` dan `PAYMENTS_WEBHOOK_SECRET`. Sediakan rahasia khusus lingkungan di luar repositori. Checkout membuat faktur lokal. Tidak ada pemanggilan gateway pembayaran eksternal, OAuth marketplace, atau migrasi basis data produksi pada pengujian ini.
