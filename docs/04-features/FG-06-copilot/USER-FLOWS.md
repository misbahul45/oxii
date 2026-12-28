# FG-06 · USER-FLOWS

UF-COP-001 · pemilik membuka `/copilot` untuk menanyakan kebijakan retur. Sistem memeriksa identitas aktif dan izin copilot:use pada tenant terpilih. Jika diterima, jawaban mencantumkan kutipan dokumen aktif.

Jika batal, kembali ke asked. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (dokumen rujukan sudah dicabut), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-COP-002 · menjawab pertanyaan usaha dengan bukti

pemilik menggunakan `/copilot/answers` untuk menjawab pertanyaan usaha dengan bukti. Hasil berhasil: **jawaban menyertakan rujukan sumber berwenang dan batas kepastian**. Jika sumber tidak tersedia atau bertentangan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
