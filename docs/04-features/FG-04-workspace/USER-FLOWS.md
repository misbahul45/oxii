# FG-04 · USER-FLOWS

Bisnis Saya. D1 menentukan bisnis dari sesi. WSP-001 dan WSP-002 hanya arsip.

- UF-BIZ-001 · USER · `/business/business` · Provisioning dan resolusi bisnis tunggal
- UF-PRF-001 · USER · `/business/profile` · Bisnis Saya dan navigasi USER
- UF-ISO-001 · USER · `/business/isolation` · Migrasi kepemilikan dan RLS

## Arsip sebelum migrasi dan referensi ID

UF-WSP-001 · pemilik membuka `/workspace` untuk memilih ruang kerja berdasarkan slug. Sistem memeriksa identitas aktif dan izin workspace:use pada tenant terpilih. Jika diterima, hanya data ruang kerja terpilih yang tampil.

Jika batal, kembali ke unselected. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (keanggotaan dicabut), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-WSP-002 · berpindah ruang kerja aktif

pemilik menggunakan `/workspaces/switch` untuk berpindah ruang kerja aktif. Hasil berhasil: **pembacaan berikutnya memakai ruang kerja yang dipilih**. Jika slug tidak dikenal atau keanggotaan telah dicabut, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
