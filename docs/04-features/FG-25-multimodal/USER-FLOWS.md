# FG-25 · USER-FLOWS

UF-MED-001 · operator membuka `/multimodal` untuk mengunggah foto nota. Sistem memeriksa identitas aktif dan izin multimodal:use pada tenant terpilih. Jika diterima, pratinjau menunggu konfirmasi tanpa pembukuan.

Jika batal, kembali ke received. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (isi berkas berbeda dari tipe deklarasi), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-MED-002 · memperbaiki hasil ekstraksi nota sebelum konfirmasi

operator menggunakan `/documents/corrections` untuk memperbaiki hasil ekstraksi nota sebelum konfirmasi. Hasil berhasil: **koreksi tampil pada pratinjau sebelum disimpan**. Jika berkas tidak terbaca atau keyakinan di bawah ambang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
