# FG-16 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-FIN-001 · D2 · saldo akun berkurang tepat Rp25000
- TASK-FIN-002 · D2 · akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger

## Alur utama

- **REQ-FIN-001** · USER dapat membukukan pengeluaran Rp25000; sistem menghasilkan **saldo akun berkurang tepat Rp25000** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: referensi transaksi telah dibukukan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-FIN-002 · mencatat pemasukan usaha

- USER dapat mencatat pemasukan usaha; hasil baca ulang adalah **akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger**.
- Jika nilai tidak positif atau mata uang tidak didukung, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
