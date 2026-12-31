# FG-09 · USER-FLOWS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

UF-CAM-001 · USER membuka `/marketing` untuk menyusun kampanye dengan batas biaya. Sistem memeriksa identitas aktif dan izin marketing:use pada bisnis dari sesi. Jika diterima, draf memuat sasaran tanpa mengirim pesan.

Jika batal, kembali ke proposed. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (biaya melebihi batas), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-CAM-002 · menyetujui kampanye sebelum penjadwalan

USER menggunakan `/marketing/campaigns/approval` untuk menyetujui kampanye sebelum penjadwalan. Hasil berhasil: **kampanye hanya dijadwalkan setelah tinjauan dan pemeriksaan anggaran**. Jika anggaran terlampaui atau konten belum ditinjau, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
