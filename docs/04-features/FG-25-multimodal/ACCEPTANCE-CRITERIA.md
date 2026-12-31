# FG-25 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-MED-001 · D3 · pratinjau menunggu konfirmasi tanpa pembukuan
- TASK-MED-002 · D3 · koreksi tampil pada pratinjau sebelum disimpan

## Alur utama

- **REQ-MED-001** · USER dapat mengunggah foto nota; sistem menghasilkan **pratinjau menunggu konfirmasi tanpa pembukuan** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: isi berkas berbeda dari tipe deklarasi.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-MED-002 · memperbaiki hasil ekstraksi nota sebelum konfirmasi

- USER dapat memperbaiki hasil ekstraksi nota sebelum konfirmasi; hasil baca ulang adalah **koreksi tampil pada pratinjau sebelum disimpan**.
- Jika berkas tidak terbaca atau keyakinan di bawah ambang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
