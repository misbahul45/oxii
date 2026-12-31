# FG-06 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-COP-001 · USER membuka `/copilot` untuk menanyakan kebijakan retur. Sistem memeriksa identitas aktif dan izin copilot:use pada bisnis dari sesi. Jika diterima, jawaban mencantumkan kutipan dokumen aktif.

Jika batal, kembali ke asked. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (dokumen rujukan sudah dicabut), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-COP-002 · menjawab pertanyaan usaha dengan bukti

USER menggunakan `/copilot/answers` untuk menjawab pertanyaan usaha dengan bukti. Hasil berhasil: **jawaban menyertakan rujukan sumber berwenang dan batas kepastian**. Jika sumber tidak tersedia atau bertentangan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.

- UF-CTX-001 · USER · `/business/ai-context` · Validasi konteks eksekusi agen

- UF-EVL-001 · USER · `/business/ai-evaluation` · Regresi orkestrasi dan evaluasi AI
