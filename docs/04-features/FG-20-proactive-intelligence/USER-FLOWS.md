# FG-20 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-SIG-001 · USER membuka `/proactive-intelligence` untuk meninjau sinyal penurunan omzet. Sistem memeriksa identitas aktif dan izin proactive-intelligence:use pada bisnis dari sesi. Jika diterima, peringatan menunjukkan nilai awal dan selisih.

Jika batal, kembali ke detected. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (periode pembanding kosong), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-SIG-002 · mengakui sinyal usaha yang telah ditinjau

USER menggunakan `/intelligence/alerts/acknowledge` untuk mengakui sinyal usaha yang telah ditinjau. Hasil berhasil: **status, alasan, aktor, dan waktu tinjau tercatat**. Jika sinyal sudah ditutup atau versi bukti berubah, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
