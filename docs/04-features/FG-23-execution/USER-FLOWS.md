# FG-23 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-EXE-001 · USER membuka `/execution` untuk menjalankan usulan yang disetujui. Sistem memeriksa identitas aktif dan izin execution:use pada bisnis dari sesi. Jika diterima, satu pekerjaan memiliki bukti hasil untuk versi tersebut.

Jika batal, kembali ke queued. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (persetujuan kedaluwarsa), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-EXE-002 · mencoba ulang langkah alur kerja yang gagal dengan aman

Pada halaman `/execution`, USER memilih **Coba lagi langkah gagal** untuk mengulang verifikasi harga. Langkah perubahan harga yang selesai tidak diulang. Lease aktif, batas percobaan, atau versi harga yang berubah menghentikan proses. Server mengenali permintaan ulang melalui `Idempotency-Key`.
