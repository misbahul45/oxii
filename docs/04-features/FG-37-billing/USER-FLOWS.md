# FG-37 · USER-FLOWS

UF-BIL-001 · pemilik membuka `/billing` untuk memeriksa konsumsi kuota bulanan. Sistem memeriksa identitas aktif dan izin billing:use pada tenant terpilih. Jika diterima, sisa kuota memakai hak paket periode aktif.

Jika batal, kembali ke pending. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (periode langganan tumpang tindih), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-BIL-002 · menangani kuota paket yang telah tercapai

pemilik menggunakan `/billing/limits` untuk menangani kuota paket yang telah tercapai. Hasil berhasil: **aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket**. Jika meter periode atau hak paket tidak tersedia, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
