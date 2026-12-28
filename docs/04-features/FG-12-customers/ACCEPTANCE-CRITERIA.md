# FG-12 · Kriteria penerimaan

## Alur utama

- **REQ-CUS-001** · staf penjualan dapat mencatat nama dan kode pelanggan; sistem menghasilkan **kode dapat dicari dalam ruang kerja** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: kode pelanggan telah dipakai.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-CUS-002 · memperbarui kontak pelanggan dengan persetujuan

- staf penjualan dapat memperbarui kontak pelanggan dengan persetujuan; hasil baca ulang adalah **kontak baru tersimpan dan perubahan sensitif diaudit**.
- Jika kontak duplikat atau tidak valid, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
