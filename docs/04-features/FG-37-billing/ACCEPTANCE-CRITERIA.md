# FG-37 · Kriteria penerimaan

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

- TASK-BIL-001 · D3 · sisa kuota memakai hak paket periode aktif
- TASK-BIL-002 · D3 · aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket
- TASK-PLN-001 · D3 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran
- TASK-SUB-001 · D3 · Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif
- TASK-PAY-001 · D3 · Callback sah ganda atau terlambat tidak menggandakan pembayaran
- TASK-MTR-001 · D3 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali

## Alur utama

- **REQ-BIL-001** · USER dapat memeriksa konsumsi kuota bulanan; sistem menghasilkan **sisa kuota memakai hak paket periode aktif** dalam bisnis sendiri pada versi yang diperiksa.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: periode langganan tumpang tindih.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-BIL-002 · menangani kuota paket yang telah tercapai

- USER dapat menangani kuota paket yang telah tercapai; hasil baca ulang adalah **aksi di atas kuota ditolak dengan informasi pemakaian dan pilihan paket**.
- Jika meter periode atau hak paket tidak tersedia, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

- REQ-PLN-001 · Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran

- REQ-SUB-001 · Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif

- REQ-PAY-001 · Callback sah ganda atau terlambat tidak menggandakan pembayaran

- REQ-MTR-001 · Permintaan serentak tidak melampaui batas dan retry dihitung sekali
