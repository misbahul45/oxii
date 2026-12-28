# Value object

| Bentuk | Aturan | Validasi batas |
|---|---|---|
| `Money` | jumlah integer dalam currency eksplisit; operasi hanya pada currency sama | nilai, currency ISO yang didukung, aturan pembulatan |
| `Quantity` | decimal dengan presisi bisnis terbatas, awal rancangan 3 digit | positif untuk order/reservasi; non-negatif untuk saldo |
| `Sku` | string ternormalisasi dan unik pada tenant | panjang, charset, normalisasi sebelum cek unik |
| `TimeWindow` | UTC start inklusif dan end eksklusif | `start < end`; timezone tenant wajib untuk hari bisnis |
| `PayloadHash` | hash kanonis dari payload yang disetujui | hitung di server; jangan percaya nilai dari browser |
| `IdempotencyKey` | nilai unik dalam tenant dan jenis operasi | wajib untuk mutasi yang dapat diulang |
| `EvidenceReference` | tenant, sumber, versi, pointer, waktu, checksum | referensi aktif dan dapat dibaca oleh tenant saat dipakai |

Contoh nilai memakai rupiah dan tiga desimal kuantitas. Keduanya adalah batas awal spesifikasi; revisi memerlukan ADR dan migrasi bila data persisten terpengaruh.

[Daftar bagian](README.md)
