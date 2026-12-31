# FG-33 · Kriteria penerimaan

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

## Alur utama

- **REQ-TEM-001** · pemilik dapat mengundang anggota dengan peran terbatas; sistem menghasilkan **undangan berlaku sekali dan memiliki tenggat** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: penerima sudah menjadi anggota.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-TEM-002 · menghapus anggota dan mencabut akses

- pemilik dapat menghapus anggota dan mencabut akses; hasil baca ulang adalah **akses anggota berhenti dan pekerjaan aktif dialihkan dengan jejak audit**.
- Jika anggota pemilik tunggal atau pekerjaan penting belum dialihkan, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.
