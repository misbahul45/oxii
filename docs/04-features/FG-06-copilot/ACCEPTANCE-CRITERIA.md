# FG-06 · Kriteria penerimaan

## Alur utama

- **REQ-COP-001** · pemilik dapat menanyakan kebijakan retur; sistem menghasilkan **jawaban mencantumkan kutipan dokumen aktif** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: dokumen rujukan sudah dicabut.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-COP-002 · menjawab pertanyaan usaha dengan bukti

- pemilik dapat menjawab pertanyaan usaha dengan bukti; hasil baca ulang adalah **jawaban menyertakan rujukan sumber berwenang dan batas kepastian**.
- Jika sumber tidak tersedia atau bertentangan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
