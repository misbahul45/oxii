# FG-16 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-FIN-001 · USER membuka `/finance` untuk membukukan pengeluaran Rp25000. Sistem memeriksa identitas aktif dan izin finance:use pada bisnis dari sesi. Jika diterima, saldo akun berkurang tepat Rp25000.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (referensi transaksi telah dibukukan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-FIN-002 · mencatat pemasukan usaha

USER menggunakan `/finance/income` untuk mencatat pemasukan usaha. Hasil berhasil: **akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger**. Jika nilai tidak positif atau mata uang tidak didukung, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
