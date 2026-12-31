# FG-03 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-ONB-001 · USER membuka `/onboarding` untuk mengonfirmasi jenis usaha dan target omzet. Sistem memeriksa identitas aktif dan izin onboarding:use pada bisnis dari sesi. Jika diterima, profil menyimpan jawaban yang dikonfirmasi.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (target omzet negatif), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-ONB-002 · melengkapi profil usaha secara manual

USER menggunakan `/onboarding/profile` untuk melengkapi profil usaha secara manual. Hasil berhasil: **nama, kategori, lokasi, dan target usaha tersimpan sebagai draf onboarding**. Jika lokasi wajib kosong atau target tidak valid, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
