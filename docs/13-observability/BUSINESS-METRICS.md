# Metrik bisnis

| Metrik | Sumber | Aturan |
|---|---|---|
| omzet terpenuhi | order dengan status pemenuhan yang disepakati | mengecualikan batal; simpan timezone dan periode |
| stok tersedia | stok fisik dikurangi reservasi yang masih aktif | tidak boleh kurang dari nol |
| margin kotor | revenue dikurangi cost dengan versi formula | tandai tidak diketahui bila cost hilang |
| tingkat pemenuhan | unit/order terpenuhi ÷ unit/order yang relevan | nyatakan denominator dan window |
| outcome aksi | hasil dibanding target pada window yang disepakati | status `inconclusive` bila data tidak cukup |

Metric definition menyimpan nama versi, sumber, filter status, timezone, pembulatan, null policy, dan owner. Snapshot menautkan nilai ke definisi dan cutoff. Jangan mengubah definisi lama tanpa version bump.

[Daftar bagian](README.md)
