# FG-29 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-PER-001 · USER membuka `/personalization` untuk memilih urutan kartu ringkasan. Sistem memeriksa identitas aktif dan izin personalization:use pada bisnis dari sesi. Jika diterima, urutan tersimpan hanya untuk akun sendiri.

Jika batal, kembali ke default. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (kartu tidak diizinkan), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-PER-002 · mengembalikan personalisasi ke pengaturan awal

USER menggunakan `/personalization/reset` untuk mengembalikan personalisasi ke pengaturan awal. Hasil berhasil: **urutan kartu dan kepadatan informasi kembali ke nilai awal tanpa mengubah data usaha**. Jika kunci preferensi tidak dikenal atau skema profil berubah, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
