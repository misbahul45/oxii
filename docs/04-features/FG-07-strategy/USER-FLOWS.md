# FG-07 · USER-FLOWS

UF-STR-001 · pemilik membuka `/strategy` untuk menentukan target margin dan tenggat. Sistem memeriksa identitas aktif dan izin strategy:use pada tenant terpilih. Jika diterima, rencana mencatat selisih dari margin awal.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (tenggat sudah lewat), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-STR-002 · meninjau kemajuan strategi terhadap KPI

pemilik menggunakan `/strategy/reviews` untuk meninjau kemajuan strategi terhadap KPI. Hasil berhasil: **kemajuan dihitung dari baseline, target, dan periode yang disepakati**. Jika baseline atau periode ukur tidak tersedia, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
