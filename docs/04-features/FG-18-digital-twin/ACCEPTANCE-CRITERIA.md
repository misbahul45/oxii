# FG-18 · Kriteria penerimaan

## Alur utama

- **REQ-TWN-001** · analis membekukan kondisi bisnis per tanggal; snapshot menyimpan tenant, waktu potong, zona waktu, versi tiap sumber metrik, dan hash konten.
- Snapshot untuk tenant, waktu potong, zona waktu, dan versi sumber yang sama memiliki payload dan hash yang sama.

## Batas dan pemulihan

- Jika sumber metrik berasal dari periode berbeda, sistem menolak pembekuan atau menandai metrik yang tidak sebanding; rentang waktu tidak disamarkan.
- Perubahan sumber setelah waktu potong tidak mengubah snapshot yang telah dibekukan.
- Retry dengan `Idempotency-Key` yang sama mengembalikan snapshot sama; request/correlation ID tetap mencatat tiap percobaan.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-TWN-002 · membandingkan snapshot usaha deterministik

- analis dapat membandingkan snapshot usaha deterministik; hasil baca ulang adalah **selisih metrik memakai versi sumber dan waktu potong yang tercatat**.
- Jika snapshot berasal dari tenant atau definisi metrik berbeda, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
