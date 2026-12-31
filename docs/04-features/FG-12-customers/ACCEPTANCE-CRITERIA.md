# FG-12 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-CUS-001 · D2 · kode dapat dicari dalam ruang kerja
- TASK-CUS-002 · D2 · kontak baru tersimpan dan perubahan sensitif diaudit

## Alur utama

- **REQ-CUS-001** · USER dapat mencatat nama dan kode pelanggan; sistem menghasilkan **kode dapat dicari dalam ruang kerja** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: kode pelanggan telah dipakai.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-CUS-002 · memperbarui kontak pelanggan dengan persetujuan

- USER dapat memperbarui kontak pelanggan dengan persetujuan; hasil baca ulang adalah **kontak baru tersimpan dan perubahan sensitif diaudit**.
- Jika kontak duplikat atau tidak valid, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
