# FG-14 · Kriteria penerimaan

## Alur utama

- **REQ-INV-001** · petugas gudang dapat mencadangkan satu unit stok terakhir; sistem menghasilkan **stok tersedia nol dan stok fisik tetap satu** dalam tenant dan versi data yang dipilih.
- Sistem membaca ulang sumber otoritatif sebelum menampilkan hasil sebagai berhasil.

## Batas dan pemulihan

- Masukan tidak valid atau prasyarat berubah menghasilkan penolakan yang dapat dijelaskan tanpa efek parsial. Kasus utama: stok telah dicadangkan pesanan lain.
- Permintaan tanpa hak atas tenant/objek ditolak tanpa membocorkan keberadaan data lintas tenant.
- `Idempotency-Key` sama menghasilkan satu efek; isi yang berubah memerlukan `Idempotency-Key` baru.

## Bukti

BDD membuktikan jalur diterima, validasi, otorisasi, dan retry. Spesifikasi tetap draft sampai kontrak dan data direview.

## REQ-INV-002 · melepas reservasi stok yang tidak lagi diperlukan

- petugas gudang dapat melepas reservasi stok yang tidak lagi diperlukan; hasil baca ulang adalah **stok tersedia bertambah satu kali dan riwayat pergerakan tetap utuh**.
- Jika reservasi telah dipenuhi atau sudah dilepas, state sebelumnya tetap utuh dan alasan penolakan dapat ditindaklanjuti.
- Retry memakai `Idempotency-Key`; request/correlation ID tetap membedakan percobaan.

## REQ-INV-004 · merekonsiliasi jumlah fisik dengan saldo stok

- petugas gudang dapat merekonsiliasi jumlah fisik dengan saldo stok; pembacaan ulang membuktikan **selisih menghasilkan adjustment terlacak tanpa menghapus riwayat pergerakan**.
- Jika hitung fisik belum disetujui atau saldo berubah sejak pembacaan, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.

## REQ-INV-003 · memindahkan stok antar lokasi

- petugas gudang dapat memindahkan stok antar lokasi; pembacaan ulang membuktikan **mutasi keluar dan masuk seimbang dalam satu transaksi dan riwayat tetap utuh**.
- Jika lokasi tujuan tidak aktif atau stok tersedia tidak cukup, kondisi sebelum operasi tetap utuh.
- `Idempotency-Key` mencegah efek ganda; request/correlation ID membedakan percobaan.
