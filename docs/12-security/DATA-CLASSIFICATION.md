# Klasifikasi data

| Kelas | Contoh | Penyimpanan/pengiriman | Logging |
|---|---|---|---|
| Public | landing content, dokumentasi umum | boleh dikirim tanpa sesi | tidak sensitif |
| Tenant operational | katalog, order, stok, metric, business profile | PostgreSQL tenant-scoped; provider hanya jika purpose/consent mengizinkan | ID referensi dan ringkasan; tanpa payload mentah |
| Personal/customer | nama, kontak, conversation, account identifier | akses minimal sesuai role dan tujuan | redaksi field dan masking |
| Confidential business | harga biaya, finance, proposal, policy | owner/role allow-list; enkripsi transport dan storage sesuai platform | tidak log nominal/payload bila tidak dibutuhkan |
| Credential/secrets | session signing secret, API key, webhook secret | server-only secret store/environment | tidak pernah ditulis ke log atau client |
| Derived AI data | embeddings, memory, summaries, checkpoints | tenant/purpose scoped; retensi mengikuti sumber dan consent | hanya metadata run yang disamarkan |

Klasifikasi dapat berubah mengikuti konteks. Jika output berasal dari sumber sensitif, output mewarisi batas sensitivitas sampai ada transformasi dan keputusan eksplisit.

[Daftar bagian](README.md)
