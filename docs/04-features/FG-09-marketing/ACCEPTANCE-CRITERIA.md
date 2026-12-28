# FG-09 · Kriteria penerimaan

## Alur utama

- **REQ-CAM-001** · pemasar dapat menyusun kampanye dengan batas biaya; sistem menghasilkan **draf memuat sasaran tanpa mengirim pesan** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: biaya melebihi batas.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-CAM-002 · menyetujui kampanye sebelum penjadwalan

- pemasar dapat menyetujui kampanye sebelum penjadwalan; hasil baca ulang adalah **kampanye hanya dijadwalkan setelah tinjauan dan pemeriksaan anggaran**.
- Jika anggaran terlampaui atau konten belum ditinjau, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
