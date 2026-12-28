# FG-34 · USER-FLOWS

UF-POL-001 · pemilik membuka `/automation-policy` untuk menetapkan batas persetujuan pengeluaran. Sistem memeriksa identitas aktif dan izin automation-policy:use pada tenant terpilih. Jika diterima, versi kebijakan baru berlaku untuk usulan berikutnya.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (nilai ambang negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-POL-002 · mengaktifkan revisi kebijakan baru

pemilik menggunakan `/automation/policies/activate` untuk mengaktifkan revisi kebijakan baru. Hasil berhasil: **evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit**. Jika revisi tidak valid atau penyetuju tidak berwenang, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
