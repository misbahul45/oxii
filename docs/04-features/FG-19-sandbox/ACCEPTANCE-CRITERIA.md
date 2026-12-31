# FG-19 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-SIM-001 · D2 · selisih margin tampil tanpa mengubah harga aktif
- TASK-SIM-002 · D2 · proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional

## Alur utama

- **REQ-SIM-001** · USER dapat menguji kenaikan harga sepuluh persen; sistem menghasilkan **selisih margin tampil tanpa mengubah harga aktif** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: biaya dasar tidak diketahui.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-SIM-002 · membandingkan beberapa skenario harga

- USER dapat membandingkan beberapa skenario harga; hasil baca ulang adalah **proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional**.
- Jika asumsi tidak lengkap atau baseline kedaluwarsa, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
