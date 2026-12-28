# Asumsi yang dipakai spesifikasi

| Asumsi | Dampak | Cara menguji sebelum perluasan |
|---|---|---|
| Satu tenant mewakili satu usaha operasional | data, kebijakan, approval dan histori dibatasi ke tenant | semua query tenant memakai ID dari konteks sesi yang tervalidasi |
| Mata uang awal adalah IDR dan nominal disimpan sebagai integer rupiah | operasi aritmetika tidak memakai float | uji batas, pembulatan, dan nominal pecahan; jangan menerima pecahan rupiah tanpa keputusan produk |
| Stok awal berupa satu saldo per produk dan lokasi default | reservasi serialisasi per tenant, produk, lokasi | kebutuhan multi-gudang memerlukan model stok per lokasi dan migrasi |
| Waktu transaksi disimpan dalam UTC; agregasi memakai zona waktu usaha | satu hari bisnis dapat berbeda dari hari UTC | uji pergantian hari dan daylight-saving pada zona yang relevan |
| rekomendasi AI tidak mengubah data operasional | aksi tulis membutuhkan persetujuan manusia yang terikat pada versi | uji bahwa tool AI hanya dapat mengajukan, sedangkan service aksi memvalidasi keputusan |
| integrasi eksternal dimulai dengan izin baca terkecil | koneksi tanpa izin tulis tidak membuat perubahan pada penyedia | simpan scope, pemilik izin, waktu, dan status pencabutan |

Asumsi ini bukan kontrak publik. Jika kebutuhan mengubah salah satunya, catat keputusan pada ADR dan revisi skema serta kontrak yang terdampak.

[Daftar bagian](README.md)
