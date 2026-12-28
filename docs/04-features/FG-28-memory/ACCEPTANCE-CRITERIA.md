# FG-28 · Kriteria penerimaan

## Alur utama

- **REQ-MEM-001** · pemilik dapat mengonfirmasi preferensi dengan bukti; sistem menghasilkan **memori dapat ditinjau dan dicabut** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: bukti tidak lagi tersedia.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-MEM-002 · mencabut memori preferensi yang telah dikonfirmasi

- pemilik dapat mencabut memori preferensi yang telah dikonfirmasi; hasil baca ulang adalah **memori tidak dipakai pada konteks baru dan koreksi tercatat**.
- Jika aktor tidak memiliki izin atau versi memori berubah, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
