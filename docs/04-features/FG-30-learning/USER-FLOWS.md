# FG-30 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-LRN-001 · USER membuka `/learning` untuk mencatat hipotesis dari evaluasi. Sistem memeriksa identitas aktif dan izin learning:use pada bisnis dari sesi. Jika diterima, hipotesis menautkan bukti tanpa mengubah kebijakan aktif.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (evaluasi belum lengkap), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-LRN-002 · meninjau hipotesis perbaikan sebelum diaktifkan

USER menggunakan `/learning/hypotheses/review` untuk meninjau hipotesis perbaikan sebelum diaktifkan. Hasil berhasil: **hipotesis mencatat bukti, peninjau, versi kebijakan, dan keputusan**. Jika bukti tidak cukup atau perubahan kebijakan belum disetujui, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
