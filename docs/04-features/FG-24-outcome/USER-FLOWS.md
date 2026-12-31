# FG-24 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-OUT-001 · USER membuka `/outcome` untuk membandingkan hasil tindakan dengan target. Sistem memeriksa identitas aktif dan izin outcome:use pada bisnis dari sesi. Jika diterima, evaluasi mencatat selisih dan jendela pengukuran.

Jika batal, kembali ke waiting. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (jendela pengukuran belum selesai), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-OUT-002 · mencatat umpan balik atas hasil terukur

USER menggunakan `/outcomes/feedback` untuk mencatat umpan balik atas hasil terukur. Hasil berhasil: **umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal**. Jika jendela ukur masih terbuka atau hasil belum diverifikasi, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
