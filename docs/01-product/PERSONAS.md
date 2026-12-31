# Persona

**Arsip sebelum [ADR-008](../03-architecture/TWO-ROLE-SAAS-ARCHITECTURE.md).** Gunakan [alokasi aktif](../10-project-management/MASTER-TASK-ALLOCATION.md) untuk PIC dan [registri dependensi](../registry/dependencies.json) untuk integrasi. Persona bisnis di bawah tidak memberikan hak akun.

Persona menjelaskan kebutuhan kerja. Persona tidak menentukan izin akun; peran menentukan izin pada tenant dan resource tertentu.

| Kelompok | Persona | Tujuan | Kebutuhan informasi | Batas keputusan |
|---|---|---|---|---|
| Usaha | Pemilik UMKM | Mengelola usaha dan menentukan arah. | Kondisi usaha, target, biaya, risiko, sumber, dan hasil. | Menetapkan kebijakan serta menyetujui tindakan sesuai izin dan batas yang berlaku. |
| Usaha | Manajer usaha | Menjaga target dan pekerjaan lintas fungsi. | Target, antrian kerja, biaya, risiko, dan status. | Mengelola operasi yang ditugaskan; persetujuan mengikuti pemisahan tugas. |
| Usaha | Manajer toko | Menjaga aktivitas harian cabang. | Penjualan, stok, anggota, dan kendala cabang. | Bertindak pada cabang yang ditugaskan. |
| Usaha | Kasir | Mencatat pesanan dan pembayaran. | Rincian transaksi, status, serta validasi jumlah. | Tidak mengubah saldo stok atau menyetujui transaksinya sendiri. |
| Usaha | Staf penjualan | Mengelola calon pelanggan dan pesanan. | Kontak yang diizinkan, percakapan, dan status pesanan. | Menggunakan data pelanggan sesuai cakupan kerja. |
| Usaha | Staf persediaan | Menjaga jumlah dan pergerakan stok. | Stok tersedia, reservasi, mutasi, dan bukti hitung. | Tidak menghapus riwayat stok atau melewati reservasi. |
| Usaha | Staf procurement | Membuat dan menerima pesanan pemasok. | Harga, kuantitas, supplier, dan penerimaan barang. | Tidak mengubah saldo stok langsung di luar receipt penerimaan. |
| Usaha | Staf pemasaran | Menyiapkan kampanye dan mengukur hasil. | Sasaran, konten, biaya, audiens, dan persetujuan. | Tidak mengirim kampanye yang belum disetujui. |
| Usaha | Staf keuangan | Mencatat dan memeriksa transaksi keuangan. | Nilai, mata uang, referensi, kategori, dan riwayat koreksi. | Koreksi memakai transaksi penyesuaian yang dapat diaudit. |
| Usaha | Staf layanan pelanggan | Menangani pertanyaan dan tiket pelanggan. | Konteks interaksi yang diizinkan, status, dan panduan aktif. | Tidak membuka data tenant atau rahasia tanpa izin khusus. |
| Usaha | Analis bisnis | Menilai perubahan dan menguji hipotesis. | Definisi metrik, sumber, baseline, dan periode. | Hipotesis tidak mengubah kebijakan aktif. |
| Usaha | Penyetuju | Memeriksa tindakan sebelum berlaku. | Payload, dampak, bukti, risiko, versi, dan masa berlaku. | Keputusan hanya berlaku untuk payload dan versi yang ditinjau. |
| Pihak luar | Akuntan eksternal | Membantu rekonsiliasi dan pelaporan. | Data keuangan yang dibatasi pada penugasan. | Tidak mengakses pelanggan atau data tenant lain. |
| Pihak luar | Konsultan usaha | Memberi analisis berdasarkan data yang disetujui. | Metrik agregat, target, asumsi, dan hasil. | Tidak membuat keputusan atau tindakan operasional atas nama pemilik. |
| Platform | Administrator platform | Menjaga konfigurasi dan ketersediaan platform. | Metadata platform, kesehatan layanan, dan audit perubahan platform. | Tidak mendapat akses implisit ke data bisnis tenant. |
| Platform | Operator dukungan | Membantu pemulihan insiden. | Kode insiden dan data minimum yang disetujui. | Akses ke data tenant memerlukan grant pemilik yang terbatas waktu. |
| Platform | Auditor platform | Memeriksa kepatuhan dan perubahan platform. | Riwayat audit dan metadata akses. | Tidak mengubah data atau membuka isi bisnis sensitif tanpa otorisasi terpisah. |

Satu orang dapat memakai beberapa peran jika pemilik tenant memberi izin. Peran tidak mengubah identitas, tenant aktif, atau kepemilikan resource.

[Peran dan matriks izin](USER-ROLES.md) · [Daftar bagian](README.md)
