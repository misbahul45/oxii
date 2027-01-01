# Bukti implementasi D2

Sebanyak 36 tugas aktif pada 16 kelompok fitur masuk peninjauan lokal. TASK-INB-002 tetap dipensiunkan. Pengguna tidak dapat mengalihkan prospek ke anggota tim lain. PIC, pemilik teknis dan cabang per cerita tetap mengikuti registri. Perubahan ini terintegrasi di `feat/d2-business-operations`.

## Cakupan antarmuka

Dokumen fitur menentukan aturan bisnis. Frame Figma `128:20547` pada berkas `FxLxs1D3GXjwfn4D04bDGT` menjadi referensi visual untuk navigasi gelap, hierarki judul dan susunan kartu. Formulir dan daftar mengikuti komponen serta token OXII.

| Fitur | Tugas | Halaman | Tujuan |
|---|---|---|---|
| FG-01 | TASK-PUB-001 | `/` | membuka ringkasan produk |
| FG-01 | TASK-PUB-002 | `/help` | membuka panduan penggunaan dan informasi privasi |
| FG-05 | TASK-CMD-001 | `/command-center` | memilih periode ringkasan penjualan |
| FG-05 | TASK-CMD-002 | `/command-center/period` | menyimpan periode ringkasan pilihan |
| FG-07 | TASK-STR-001 | `/strategy` | menentukan target margin dan tenggat |
| FG-07 | TASK-STR-002 | `/strategy/reviews` | meninjau kemajuan strategi terhadap KPI |
| FG-08 | TASK-MKT-001 | `/market-intelligence` | mencatat harga pesaing beserta sumber |
| FG-08 | TASK-MKT-002 | `/market/compare` | membandingkan observasi harga pesaing |
| FG-09 | TASK-CAM-001 | `/marketing` | menyusun kampanye dengan batas biaya |
| FG-09 | TASK-CAM-002 | `/campaigns/{campaign_id}/approval` | menyetujui kampanye sebelum penjadwalan |
| FG-10 | TASK-SAL-001 | `/sales` | mengonfirmasi dua unit produk dalam pesanan |
| FG-10 | TASK-SAL-002 | `/orders/{order_id}/cancel` | membatalkan pesanan sebelum pemenuhan |
| FG-10 | TASK-SAL-003 | `/orders/{order_id}/payments` | mencatat pembayaran pesanan |
| FG-10 | TASK-SAL-004 | `/orders/{order_id}/returns` | mencatat retur dan pengembalian dana |
| FG-10 | TASK-SAL-005 | `/orders/{order_id}/fulfillment` | mencatat pemenuhan dan pengiriman pesanan |
| FG-11 | TASK-INB-001 | `/inbox` | menautkan percakapan ke pelanggan |
| FG-12 | TASK-CUS-001 | `/customers` | mencatat nama dan kode pelanggan |
| FG-12 | TASK-CUS-002 | `/customers/{customer_id}/contact` | memperbarui kontak pelanggan dengan persetujuan |
| FG-13 | TASK-PRD-001 | `/catalog` | mendaftarkan SKU dan nama produk |
| FG-13 | TASK-PRD-002 | `/products/{product_id}/archive` | mengarsipkan produk tanpa menghapus riwayat |
| FG-14 | TASK-INV-001 | `/inventory` | mencadangkan satu unit stok terakhir |
| FG-14 | TASK-INV-002 | `/stock-reservations/{reservation_id}/release` | melepas reservasi stok yang tidak lagi diperlukan |
| FG-14 | TASK-INV-003 | `/stock-transfers` | memindahkan stok antar lokasi |
| FG-14 | TASK-INV-004 | `/stock-reconciliations` | merekonsiliasi jumlah fisik dengan saldo stok |
| FG-15 | TASK-PUR-001 | `/procurement` | mencatat pesanan pembelian ke pemasok |
| FG-15 | TASK-PUR-002 | `/purchase-orders/{order_id}/receipts` | mencatat penerimaan barang sebagian |
| FG-16 | TASK-FIN-001 | `/finance` | membukukan pengeluaran Rp25000 |
| FG-16 | TASK-FIN-002 | `/finance/income` | mencatat pemasukan usaha |
| FG-17 | TASK-ANA-001 | `/analytics` | menghitung omzet pesanan terpenuhi per hari |
| FG-17 | TASK-ANA-002 | `/analytics/period-comparison` | membandingkan periode yang setara |
| FG-18 | TASK-TWN-001 | `/digital-twin` | membekukan kondisi bisnis per tanggal |
| FG-18 | TASK-TWN-002 | `/digital-twin/snapshots/compare` | membandingkan snapshot usaha deterministik |
| FG-19 | TASK-SIM-001 | `/sandbox` | menguji kenaikan harga sepuluh persen |
| FG-19 | TASK-SIM-002 | `/sandbox/scenarios/compare` | membandingkan beberapa skenario harga |
| FG-24 | TASK-OUT-001 | `/outcome` | membandingkan hasil tindakan dengan target |
| FG-24 | TASK-OUT-002 | `/outcomes/feedback` | mencatat umpan balik atas hasil terukur |

## Perjalanan pertama

- Pengunjung dapat membaca halaman utama, panduan dan privasi. `GET /api/v1/help` mengembalikan tautan publik tanpa membuat sesi. Halaman publik dirender langsung oleh web.
- USER terverifikasi membuat pelanggan dan produk dengan harga jual, lalu menambah pemasok di `/procurement/suppliers`. Penerimaan sebagian menambah stok sesuai jumlah yang diterima. Pembuatan pesanan pembelian saja tidak menambah stok.
- Draf di `/sales/drafts` mendukung reservasi manual. Konfirmasi menghitung ulang harga dan mengikat stok satu kali. Pelunasan mendahului pemenuhan. Batas retur dan pengembalian dana memperhitungkan seluruh retur sebelumnya.
- Tambah lokasi di `/inventory/locations`. Saat transfer pertama, lokasi asal menjadi lokasi utama untuk saldo produk yang belum dialokasikan. Penerimaan berikutnya masuk ke lokasi utama. Pengurangan stok global memakai lokasi utama terlebih dahulu lalu urutan kode lokasi. Transfer antar lokasi menjaga jumlah stok usaha. Kebijakan alokasi ini perlu ditinjau pemilik produk.
- Tambah rekening di `/finance/accounts`. Saldo awal nol dan saldo transaksi berasal dari pemasukan dikurangi pengeluaran. Omzet penjualan berasal dari pesanan terpenuhi. Simulasi harga membutuhkan harga aktif dan biaya pembelian.
- Analitik dan pusat kendali memakai zona waktu usaha, tanggal awal inklusif dan tanggal akhir eksklusif. Simpan periode setelah metrik harian lengkap. Evaluasi hasil membutuhkan eksekusi yang sudah selesai dan metrik yang sesuai.

## Batas data

`/bff/operations` memetakan ID operasi ke rute tetap, membatasi masukan dan meneruskan kunci idempotensi. Pembacaan terautentikasi melalui `GET /api/v1/commerce`, `/api/v1/growth` dan `/api/v1/insights`. Perintah memakai sesi, isolasi tenant, transaksi PostgreSQL, pemeriksaan kepemilikan dan tanda terima operasi. Tabel fondasi dan workspace_records menampung data tanpa migrasi baru. Nama event perintah dicatat pada AuditLog. Pengiriman ke broker eksternal tidak diuji.

## Verifikasi

Pengujian lokal memakai Docker, PostgreSQL, Redis dan penyedia model mock. Tiga pekerja Mistral membantu implementasi modul commerce, growth dan insights. Pengujian tidak memakai kredensial produksi.

| Pemeriksaan | Hasil lokal |
|---|---|
| CI lokal | `bun run check:ci` lulus, termasuk build produksi dan smoke test |
| Integrasi PostgreSQL dan Redis | 231 lulus, satu peringatan Pydantic terkait alias pada pengujian tim |
| Lint web | Dua peringatan navigasi pada dashboard-page.tsx dan bff-client.ts |
| Unit API dan web | 849 API dan 504 web lulus |
| OpenAPI dan klien | 135 path sinkron |
| Playwright | 17 lulus pada business-operations.spec.ts, landing.spec.ts dan public-help.spec.ts |
| Smoke | Login, penyelesaian job dan pembacaan event lulus |
| k6 | 1 pengguna virtual selama satu menit, 35 iterasi, 105 pemeriksaan lulus, 0 dari 107 permintaan gagal |
| Registri | 39 fitur dan 2.604 entri, tautan serta dependensi valid |

Playwright memeriksa pembuatan pelanggan, konflik kode, persetujuan kontak, percakapan, perbandingan pasar pada layar kecil, kampanye, strategi, pembelian, penerimaan sebagian, draf, pembayaran, pemenuhan, retur, bukti setelah pembacaan ulang, simulasi harga, transaksi rekening, omzet, potret usaha dan periode pusat kendali. Skenario gabungan ini belum menguji setiap cabang BDD.

Untuk membuat USER uji terpisah, jalankan `uv run --locked python -m tests.integration.business_fixture` dari direktori API dalam container pengembangan. Perintah mencetak lokasi berkas kredensial privat dalam container. Pasang salinannya secara read-only di `/workspace/.oxii-demo-credentials` khusus untuk container Playwright. Pertahankan kredensial demo utama. Pengujian k6 memakai berkas yang sama melalui `--env-file` dan jaringan container API lokal pada port 8001.

k6 menguji pembacaan growth, commerce dan insights dengan volume kecil. Hasil ini belum mengukur kapasitas produksi, konkurensi mutasi atau ketahanan jangka panjang. Kesamaan piksel, penerimaan produksi dan deployment belum diuji. Status tetap IN_REVIEW.
