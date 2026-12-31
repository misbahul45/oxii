# FG-14 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-INV-001 · USER membuka `/inventory` untuk mencadangkan satu unit stok terakhir. Sistem memeriksa identitas aktif dan izin inventory:use pada bisnis dari sesi. Jika diterima, stok tersedia nol dan stok fisik tetap satu.

Jika batal, kembali ke available. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (stok telah dicadangkan pesanan lain), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-INV-002 · melepas reservasi stok yang tidak lagi diperlukan

Petugas gudang meminta pelepasan dengan reservation ID dan `Idempotency-Key`. Hanya reservasi pending yang boleh dilepas. Status consumed atau released menghasilkan konflik tanpa menambah stok tersedia. Request/correlation ID mencatat percobaan.

## UF-INV-004 · merekonsiliasi jumlah fisik dengan saldo stok

USER menggunakan `/inventory/merekonsiliasi-jumlah-fisik-dengan` untuk merekonsiliasi jumlah fisik dengan saldo stok. Hasilnya **selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan**. Jika hitung fisik belum disetujui atau saldo berubah sejak pembacaan, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

## UF-INV-003 · memindahkan stok antar lokasi

USER menggunakan `/inventory/memindahkan-stok-antar-lokasi` untuk memindahkan stok antar lokasi. Hasilnya **mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh**. Jika lokasi tujuan tidak aktif atau stok tersedia tidak cukup, tidak ada perubahan parsial; sistem mengarahkan pemulihan sebelum percobaan baru. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
