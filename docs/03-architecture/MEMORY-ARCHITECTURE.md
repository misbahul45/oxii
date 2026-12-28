# Arsitektur memori

Memori disusun menurut sumber kebenaran, bukan digabung menjadi satu embedding tanpa klasifikasi.

| Lapisan | Isi | Umur dan otoritas |
|---|---|---|
| Operasional | transaksi, saldo, status | authoritative; dikuasai domain service |
| Profil dan preferensi | tujuan dan pilihan pengguna | dapat direvisi atau dicabut |
| Dokumen | versi kebijakan dan panduan | hanya versi terbit yang dapat dirujuk |
| Relasi usaha | hubungan produk, pelanggan, kategori | query relasional tenant-scoped |
| Percakapan | pesan dan ringkasan thread | konteks sesi; bukan fakta bisnis tanpa verifikasi |
| Pengalaman agent | trace minimum, keputusan tool, evaluasi | tidak boleh memperluas izin |
| Outcome | hasil dan feedback terukur | evidence untuk evaluasi, bukan kebenaran universal |
| Policy | aturan yang ditinjau dan diterbitkan | hanya owner/role berwenang yang dapat mengubah |

Mulai dengan PostgreSQL relational dan full-text search. Gunakan pgvector/hybrid retrieval bila evaluasi corpus menunjukkan peningkatan pada recall/precision yang dibutuhkan. Pertimbangkan graph khusus hanya bila query relasi dan volume gagal memenuhi target setelah indeks/query diperbaiki.

Cabut akses dengan filter pada setiap query. Retensi dan penghapusan harus merambat ke index, cache, checkpoint, salinan provider, dan backup sesuai kebijakan yang disetujui.

[Daftar bagian](README.md)
