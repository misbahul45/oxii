# FG-04 · Kriteria penerimaan

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.


- TASK-BIZ-001 · D1 · Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
- TASK-PRF-001 · D1 · Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
- TASK-ISO-001 · D1 · Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua
- REQ-BIZ-001 · Dua registrasi serentak menghasilkan satu bisnis, akses silang ditolak
- REQ-PRF-001 · Profil tersimpan tanpa pemilih slug, undangan dan rute ganti bisnis ditutup
- REQ-ISO-001 · Konflik multi-bisnis masuk karantina, transaksi lama utuh dan RLS menolak akun kedua

## Arsip sebelum migrasi dan referensi ID

## Alur utama

- **REQ-WSP-001** · pemilik dapat memilih ruang kerja berdasarkan slug; sistem menghasilkan **hanya data ruang kerja terpilih yang tampil** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: keanggotaan dicabut.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-WSP-002 · berpindah ruang kerja aktif

- pemilik dapat berpindah ruang kerja aktif; hasil baca ulang adalah **pembacaan berikutnya memakai ruang kerja yang dipilih**.
- Jika slug tidak dikenal atau keanggotaan telah dicabut, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
