# FG-35 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-NTF-001 · D1 · jumlah belum dibaca berkurang sekali
- TASK-NTF-002 · D1 · hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna

## Alur utama

- **REQ-NTF-001** · USER dapat menandai pemberitahuan sebagai dibaca; sistem menghasilkan **jumlah belum dibaca berkurang sekali** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: pemberitahuan milik akun lain.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-NTF-002 · mengubah preferensi pemberitahuan per kategori

- USER dapat mengubah preferensi pemberitahuan per kategori; hasil baca ulang adalah **hanya kategori terpilih yang dikirim dan preferensi tersimpan per pengguna**.
- Jika kategori tidak dikenal atau kanal tidak tersedia, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
