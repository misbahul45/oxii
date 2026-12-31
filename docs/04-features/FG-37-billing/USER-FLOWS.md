# FG-37 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-BIL-001 · USER membuka `/billing` untuk memeriksa konsumsi kuota bulanan. Sistem memeriksa identitas aktif dan izin billing:use pada bisnis dari sesi. Jika diterima, sisa kuota memakai hak paket periode aktif.

Jika batal, kembali ke pending. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (periode langganan tumpang tindih), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-BIL-002 · menangani kuota paket yang telah tercapai

USER menggunakan `/billing/limits` untuk menangani kuota paket yang telah tercapai. Hasil berhasil: **aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket**. Jika meter periode atau hak paket tidak tersedia, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

- UF-PLN-001 · ADMIN · `/admin/plans` · Kelola paket dan hak fitur

- UF-SUB-001 · USER · `/business/subscriptions` · Terapkan siklus langganan

- UF-PAY-001 · USER · `/business/payments` · Verifikasi checkout dan faktur

- UF-MTR-001 · USER · `/business/usage` · Reservasi dan pencatatan kuota
