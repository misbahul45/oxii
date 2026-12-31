# FG-33 · USER-FLOWS

Pensiun. Simpan audit lama. Tutup undangan, keanggotaan dan pengalihan peran.

## Arsip sebelum migrasi dan referensi ID

UF-TEM-001 · pemilik membuka `/team` untuk mengundang anggota dengan peran terbatas. Sistem memeriksa identitas aktif dan izin team:use pada tenant terpilih. Jika diterima, undangan berlaku sekali dan memiliki tenggat.

Jika batal, kembali ke draft. Jika hasil belum diketahui, cari berdasarkan request ID sebelum mengulang. Periksa penyebab (penerima sudah menjadi anggota), perbarui masukan dari sumber terbaru lalu ulangi dengan referensi baru bila isi berubah.

## UF-TEM-002 · menghapus anggota dan mencabut akses

pemilik menggunakan `/team/members/remove` untuk menghapus anggota dan mencabut akses. Hasil berhasil: **akses anggota berhenti dan pekerjaan aktif dialihkan dengan jejak audit**. Jika anggota pemilik tunggal atau pekerjaan penting belum dialihkan, operasi tidak menghasilkan efek parsial. Request/correlation ID melacak percobaan; `Idempotency-Key` mencegah efek ganda.
