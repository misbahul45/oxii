# Penerimaan lokal untuk empat PIC

Bukti dibagi menurut PIC akuntabel. Nama profesi pada kolom owner menjelaskan keahlian teknis. Lima tugas pensiun tetap di luar 96 tugas aktif.

| PIC | Tugas aktif | Bukti |
|---|---:|---|
| PM | 20 | [Orkestrasi, AI, pengetahuan dan eksekusi](PM-EVIDENCE-V5.md) |
| D1 | 21 | [Identitas, bisnis dan keputusan](D1-ACCEPTANCE.md) |
| D2 | 36 | [Transaksi, pemasaran dan pelaporan](D2-ACCEPTANCE.md) |
| D3 | 19 | [Tagihan dan layanan platform](D3-ACCEPTANCE.md) serta enam tugas di bawah |

## Enam tugas D3 lain

| Tugas | Perilaku teruji | Bukti browser |
|---|---|---|
| TASK-MED-001, TASK-MED-002 | Foto nota dipratinjau, nominal dikoreksi lalu dibaca ulang. Koreksi tidak otomatis membukukan transaksi. | [Nota](../../apps/web/e2e/receipts.spec.ts) |
| TASK-INT-001, TASK-INT-002 | Persetujuan baca katalog terikat akun dan waktu. Permintaan tulis tetap tertunda. Pemutusan koneksi bertahan setelah muat ulang. Referensi vault tidak dikirim ke browser. | [Koneksi](../../apps/web/e2e/catalog-connection.spec.ts) |
| TASK-SYN-001, TASK-SYN-002 | CSV kosong dan kolom bergeser ditolak. Tanda kutip melindungi koma. Konfirmasi hanya memasukkan baris valid. | [Impor](../../apps/web/e2e/catalog-import.spec.ts) |

## Tujuh kontrak PM dan D1

Klien D1 menggunakan awalan `/api/v1/`. Klien workspace PM menggunakan `/api/v1/workspace/`. Sufiks berikut berlaku pada kedua awalan.

| Metode | Sufiks |
|---|---|
| GET | notifications |
| POST | notifications/requests |
| POST | notifications/preferences |
| POST | approval/requests |
| POST | approvals/{approval_id}/revision |
| POST | automation-policy/requests |
| POST | automation/policies/{policy_id}/activate |

Klien lama yang mengirim workspace_slug di query GET atau objek JSON POST tetap diteruskan melalui middleware. Identitas, otorisasi dan kunci idempotensi tetap diperiksa di server. [Uji kompatibilitas](../../apps/api/tests/unit/test_workspace_compatibility.py) memeriksa pasangan operationId dan pengiriman ulang badan terfragmentasi. Halaman /notifications menampilkan notifikasi akun. Ikon lonceng menuju /notifications/activity untuk aktivitas bisnis.

## Bukti eksekusi di Docker

- Unit API 1.045 lulus dan web 573 lulus. Kontrak OpenAPI dan klien Orval sinkron.
- Integrasi PostgreSQL dan Redis 289 lulus. Pengujian terarah setelah koreksi versi ADMIN mencakup 30 uji administrasi, pembayaran dan kompatibilitas yang lulus.
- Playwright lintas fitur awal 56 dari 57 lulus. Lima uji paket, koneksi dan impor lulus setelah perbaikan, termasuk kasus akses USER yang semula gagal.
- Playwright PM awal 14 dari 15 lulus. Setelah perbaikan sidebar, skenario navigasi desktop dan seluler lulus dua kali berturut-turut.
- Smoke login, penyelesaian job dan event lulus. Uji baca k6 operasi bisnis selama satu menit menghasilkan 123 pemeriksaan lulus dari 123 dan nol permintaan HTTP gagal dari 125.

## Batas verifikasi

VERIFIED menunjukkan penerimaan implementasi lokal. Uji memakai PostgreSQL dan Redis lokal. Skenario retry browser PM memakai respons BFF terkontrol. Pengujian tidak mengirim pembayaran, email pelanggan atau OAuth marketplace nyata. Empat kontrak usulan IDN, SES, CTX dan EVL tetap internal melalui layanan yang sudah ada. Rute publik tambahan tidak dibuka. Migrasi produksi dan kapasitas layanan eksternal memerlukan pemeriksaan operasional terpisah.
