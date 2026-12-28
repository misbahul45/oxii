# FG-26 · Kriteria penerimaan

## Alur utama

- **REQ-KNO-001** · editor dapat menerbitkan revisi panduan retur; sistem menghasilkan **pencarian mengutip versi yang diterbitkan** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: dokumen sumber kosong.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-KNO-002 · mengarsipkan versi pengetahuan yang usang

- editor dapat mengarsipkan versi pengetahuan yang usang; hasil baca ulang adalah **versi lama tidak dipakai pada pencarian baru dan tetap dapat diaudit**.
- Jika dokumen tidak memiliki versi aktif lain, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
