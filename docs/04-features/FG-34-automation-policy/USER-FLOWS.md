# FG-34 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-POL-001 · USER membuka `/automation-policy` untuk menetapkan batas persetujuan pengeluaran. Sistem memeriksa identitas aktif dan izin automation-policy:use pada bisnis dari sesi. Jika diterima, versi kebijakan baru berlaku untuk usulan berikutnya.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (nilai ambang negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-POL-002 · mengaktifkan revisi kebijakan baru

USER menggunakan `/automation/policies/activate` untuk mengaktifkan revisi kebijakan baru. Hasil berhasil: **evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit**. Jika revisi tidak valid atau penyetuju tidak berwenang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
