# Kesenjangan dari spesifikasi ke produk

| Kesenjangan | Risiko | Bukti penutup |
|---|---|---|
| Feature group masih berupa rancangan | implementer dapat salah membaca label sebagai endpoint aktif | status `SPECIFIED` pada feature dan task; hasil cek kode saat task dibuka |
| kontrak REST, event, dan tool belum seluruhnya diwujudkan | web dan API dapat menyimpang saat dibangun terpisah | OpenAPI hasil generate, schema event terversi, contract test |
| fondasi tabel belum mengimplementasikan transaksi bisnis | data tersimpan tanpa kebijakan layanan yang benar | repository/service/router dan integration test per feature |
| angka metrik bergantung pada status pesanan dan zona waktu | laporan omzet dapat berbeda dari buku transaksi | definisi metric, fixture berzona waktu, dan rekonsiliasi sumber |
| rekomendasi AI berpotensi terdengar yakin saat bukti tipis | keputusan bisnis dapat memakai klaim tanpa sumber | evaluasi abstain, kutipan sumber, dan batas alat |
| implementasi flow lintas modul belum terbukti lengkap | efek samping dapat menggandakan stok, saldo, atau job | uji idempotensi, rollback, lease, dan konkurensi |
| angka coverage fitur belum menjadi baseline lengkap | target dapat tertukar dengan hasil aktual | laporan coverage dari perintah resmi di Docker untuk commit tertentu |

Urutan penutupan dimulai dari skema dan kontrak, kemudian service, antarmuka, dan alur browser. Lihat [tahap](../11-engineering-loop/CURRENT-STATE.md) sebelum memilih pekerjaan.

[Daftar bagian](README.md)
