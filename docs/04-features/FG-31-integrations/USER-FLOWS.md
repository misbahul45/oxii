# FG-31 · USER-FLOWS

UF-INT-001 · pemilik membuka `/integrations` untuk mengizinkan koneksi baca katalog. Sistem memeriksa identitas aktif dan izin integrations:use pada tenant terpilih. Jika diterima, koneksi mencatat cakupan dan waktu persetujuan.

Jika batal, kembali ke pending. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (penyedia meminta izin tulis), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-INT-002 · memutus koneksi penyedia eksternal

pemilik menggunakan `/integrations/disconnect` untuk memutus koneksi penyedia eksternal. Hasil berhasil: **rujukan kredensial dicabut dan sinkronisasi berikutnya berhenti**. Jika sinkronisasi aktif belum berhenti dengan aman, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
