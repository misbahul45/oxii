# FG-25 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-MED-001 · USER membuka `/multimodal` untuk mengunggah foto nota. Sistem memeriksa identitas aktif dan izin multimodal:use pada bisnis dari sesi. Jika diterima, pratinjau menunggu konfirmasi tanpa pembukuan.

Jika batal, kembali ke received. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (isi berkas berbeda dari tipe deklarasi), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-MED-002 · memperbaiki hasil ekstraksi nota sebelum konfirmasi

USER menggunakan `/documents/corrections` untuk memperbaiki hasil ekstraksi nota sebelum konfirmasi. Hasil berhasil: **koreksi tampil pada pratinjau sebelum disimpan**. Jika berkas tidak terbaca atau keyakinan di bawah ambang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
