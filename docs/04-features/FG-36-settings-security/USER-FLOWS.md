# FG-36 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-SEC-001 · USER membuka `/settings-security` untuk mencabut izin pemrosesan opsional. Sistem memeriksa identitas aktif dan izin settings-security:use pada bisnis dari sesi. Jika diterima, riwayat mencatat pencabutan dan tujuan pemrosesan.

Jika batal, kembali ke granted. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (tujuan pemrosesan tidak dikenal), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SEC-002 · mencabut persetujuan pemrosesan AI opsional

USER menggunakan `/settings/consent/revoke` untuk mencabut persetujuan pemrosesan AI opsional. Hasil berhasil: **pemrosesan opsional berikutnya berhenti dan status persetujuan terbaru tercatat**. Jika peminta bukan pemilik data yang berwenang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
