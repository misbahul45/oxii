# FG-16 · Kriteria penerimaan

## Alur utama

- **REQ-FIN-001** · bendahara dapat membukukan pengeluaran Rp25000; sistem menghasilkan **saldo akun berkurang tepat Rp25000** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: referensi transaksi telah dibukukan.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-FIN-002 · mencatat pemasukan usaha

- bendahara dapat mencatat pemasukan usaha; hasil baca ulang adalah **akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger**.
- Jika nilai tidak positif atau mata uang tidak didukung, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
