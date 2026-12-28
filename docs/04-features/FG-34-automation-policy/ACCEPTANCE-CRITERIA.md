# FG-34 · Kriteria penerimaan

## Alur utama

- **REQ-POL-001** · pemilik dapat menetapkan batas persetujuan pengeluaran; sistem menghasilkan **versi kebijakan baru berlaku untuk usulan berikutnya** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: nilai ambang negatif.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-POL-002 · mengaktifkan revisi kebijakan baru

- pemilik dapat mengaktifkan revisi kebijakan baru; hasil baca ulang adalah **evaluasi baru memakai revisi aktif dan keputusan lama tetap dapat diaudit**.
- Jika revisi tidak valid atau penyetuju tidak berwenang, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
