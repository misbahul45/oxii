# FG-19 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-SIM-001 · USER membuka `/sandbox` untuk menguji kenaikan harga sepuluh persen. Sistem memeriksa identitas aktif dan izin sandbox:use pada bisnis dari sesi. Jika diterima, selisih margin tampil tanpa mengubah harga aktif.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (biaya dasar tidak diketahui), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SIM-002 · membandingkan beberapa skenario harga

USER menggunakan `/sandbox/compare` untuk membandingkan beberapa skenario harga. Hasil berhasil: **proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional**. Jika asumsi tidak lengkap atau baseline kedaluwarsa, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
