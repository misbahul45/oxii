# Peran pengguna

> **Terlampaui (superseded).** Matriks 17 peran di dokumen ini adalah model otorisasi lama. Model produk aktif saat ini hanya memiliki dua peran aplikasi, `ADMIN` dan `USER`, dengan satu bisnis per USER. Lihat [model produk dua peran](TWO-ROLE-PRODUCT-MODEL.md) dan [arsitektur dua peran](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md). Dokumen ini dipertahankan sebagai catatan historis dan referensi migrasi.

Peran memberi izin pada resource tertentu. Persona menjelaskan kebutuhan kerja dan tidak memberi akses.

Kode kolom untuk matriks izin:

- `Owner`: pemilik tenant.
- `BM`: manajer usaha.
- `Toko`: manajer toko.
- `Kasir`: kasir.
- `Sales`: staf penjualan.
- `Stok`: staf persediaan.
- `Proc`: staf procurement.
- `Pemas`: staf pemasaran.
- `Keu`: staf keuangan.
- `Layanan`: staf layanan pelanggan.
- `Analis`: analis bisnis.
- `Setuju`: penyetuju.
- `Akuntan`: akuntan eksternal.
- `Konsultan`: konsultan usaha.
- `Platform`: administrator platform.
- `Support`: operator dukungan.
- `Auditor`: auditor platform.

`✓` memberi izin sesuai resource yang tercantum. `△` memerlukan permission eksplisit, tenant dan resource yang cocok, serta syarat tindakan. `—` tidak memberi izin. Bahkan `✓` tidak membuka tenant lain.

| Tindakan | Owner | BM | Toko | Kasir | Sales | Stok | Proc | Pemas | Keu | Layanan | Analis | Setuju | Akuntan | Konsultan | Platform | Support | Auditor |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Baca | ✓ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ |
| Buat | ✓ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | — | — | △ | △ | △ | — |
| Perbarui | ✓ | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | — | — | △ | △ | △ | — |
| Arsipkan | ✓ | △ | △ | — | — | △ | △ | △ | — | — | — | — | — | — | △ | — | — |
| Setujui | △ | △ | △ | — | — | — | — | — | △ | — | — | △ | — | — | — | — | — |
| Tolak | △ | △ | △ | — | — | — | — | — | △ | — | — | △ | — | — | — | — | — |
| Jalankan | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | — | — | — | — | — | — | — |
| Ekspor | ✓ | △ | △ | — | △ | △ | △ | △ | △ | — | △ | △ | △ | — | △ | △ | △ |
| Impor | ✓ | △ | △ | — | — | △ | △ | — | △ | — | — | — | △ | — | △ | — | — |
| Konfigurasi | ✓ | △ | △ | — | — | △ | △ | △ | △ | △ | — | — | — | — | ✓ | — | — |
| Undang anggota | ✓ | △ | △ | — | — | — | — | — | — | — | — | — | — | — | △ | — | — |
| Kelola peran | ✓ | △ | △ | — | — | — | — | — | — | — | — | — | — | — | △ | — | — |
| Kelola otomasi | ✓ | △ | — | — | — | — | — | — | — | — | — | — | — | — | △ | — | — |
| Kelola pengaturan keuangan | ✓ | △ | — | — | — | — | — | — | △ | — | — | — | — | — | — | — | — |
| Akses data sensitif | △ | △ | △ | △ | △ | △ | △ | △ | △ | △ | — | △ | △ | — | — | △ | — |
| Akses riwayat audit | △ | △ | △ | — | — | △ | △ | — | △ | △ | △ | △ | △ | — | △ | △ | ✓ |

Resource setiap izin dibatasi oleh tenant aktif, kepemilikan objek, assignment, dan status objek. Izin cabang hanya berlaku jika fitur menetapkan cabang dan parent scope tenant tetap diperiksa. Sistem memeriksa ulang izin saat operasi, bukan hanya saat pengguna membuka halaman.

## Pemisahan tugas

Penyetuju dapat melihat payload, bukti, risiko, versi, dan expiry untuk usulan yang ditugaskan. Penyetuju dapat menyetujui atau menolak sesuai policy. Penyetuju tidak mengubah payload atau menjalankan tindakan lewat keputusan yang sama. Pemilik dan manajer juga tidak dapat menyetujui usulannya sendiri bila policy melarang self-approval.

Staf keuangan dapat mencatat transaksi dalam cakupan tugasnya. Akses untuk mengelola pengaturan keuangan membutuhkan izin terpisah. Akuntan eksternal hanya menerima data dan fungsi impor atau ekspor yang tercantum pada grant. Konsultan mendapat data agregat yang disetujui, tanpa akses tulis operasional.

Administrator platform mengelola metadata dan konfigurasi platform. Peran tersebut tidak memberi hak atas isi bisnis tenant. Operator dukungan hanya dapat membaca data tenant setelah pemilik memberi grant dengan alasan, resource, dan waktu kedaluwarsa. Auditor platform membaca audit sesuai lingkup audit dan tidak mengubah state bisnis.

## Transfer kepemilikan

Transfer hanya berlaku ke anggota tenant aktif yang menerima tanggung jawab. Pemilik saat ini mengonfirmasi transfer dengan autentikasi ulang. Sistem memperbarui pemilik dan riwayat audit dalam satu transaksi. Target transfer harus tetap menjadi anggota pada saat commit. Transfer tidak menghapus histori, transaksi, atau pekerjaan.

Setelah transfer, pemilik lama kehilangan izin yang melekat pada peran Owner. Pemilik baru menerima izin Owner sesuai policy. Persetujuan yang bergantung pada kewenangan pemilik lama menjadi usang dan memerlukan peninjauan ulang.

## Penghapusan anggota dan pencabutan izin

Saat pemilik menghapus anggota, sistem mencabut membership dan seluruh permission efektif anggota pada tenant. Operasi baru dari anggota tersebut ditolak setelah perubahan commit. Sistem mencatat aktor, alasan, waktu, tenant, dan resource yang terdampak.

Workflow aktif memeriksa ulang membership, permission, tenant, versi payload, dan approval sebelum setiap efek samping. Jika izin dicabut sebelum efek eksternal, sistem menghentikan langkah berikutnya dan menandai workflow sebagai perlu ditinjau. Sistem mempertahankan hasil langkah yang sudah selesai.

Jika pemanggil tidak tahu apakah efek eksternal selesai, sistem merekonsiliasi request ID dan status provider sebelum retry. Sistem tidak mengulang efek yang mungkin sudah terjadi. Grant dukungan yang berakhir atau dicabut juga menghentikan akses pada pembacaan berikutnya.

## Batas bukti

Matriks ini adalah target otorisasi produk. Ia tidak menyatakan bahwa semua peran atau grant sudah tersedia di aplikasi. Setiap task implementasi harus membuktikan pemeriksaan tenant dan permission pada layanan yang menjalankan operasi.

[Persona produk](PERSONAS.md) · [Kontrak otorisasi](../07-contracts/AUTHORIZATION.md) · [Daftar bagian](README.md)
