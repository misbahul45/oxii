# Kontrol akses

Dokumen ini adalah matriks kanonik untuk model Two-Role Single-Business SaaS. Acuan bentuk data berada di [skema penyedia](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md) dan model produk berada di [produk dua peran](../01-product/TWO-ROLE-PRODUCT-MODEL.md).

Satu-satunya role akun adalah `ADMIN` dan `USER`. Authentication saja tidak cukup. Server juga memeriksa status akun, kepemilikan bisnis, subscription status, entitlement, usage, resource state, dan policy version.

| Aksi | `USER` | `ADMIN` |
|---|---|---|
| Baca modul bisnis | Seluruh modul pada bisnis sendiri sesuai entitlement dan kuota | Metadata platform, bukan konten privat pelanggan |
| Ubah data bisnis | Bisnis sendiri dengan validasi dan idempotency | Tidak melalui permissions administrasi biasa |
| Kelola akun | Profil, keamanan, session, dan consent sendiri | Menangguhkan, memulihkan, dan mencabut session dengan alasan serta audit |
| Kelola plan dan subscription | Lihat plan, checkout, dan riwayat bisnis sendiri | Kelola plan dan subscription dengan konfirmasi, alasan, history, dan audit |
| Konfirmasi tindakan AI | Keputusan langsung pada proposal bisnis sendiri dengan reautentikasi bila disyaratkan | Tidak dapat menyetujui tindakan AI pelanggan |
| Eksekusi tindakan AI | Service setelah semua guard dan recheck lulus | Tidak dapat mengeksekusi tindakan AI pelanggan |
| Dukungan | Membuka dan mengikuti tiket untuk bisnis sendiri | Menangani tiket platform dan grant privat yang sah |
| Audit | Riwayat yang berkaitan dengan akun dan bisnis sendiri sesuai policy | Audit platform tanpa payload sensitif yang tidak diperlukan |
| Ekspor data | Data bisnis sendiri sesuai policy dan entitlement | Hanya scope dukungan atau compliance yang eksplisit dan diaudit |

Registrasi publik selalu membuat `USER` dan tidak menerima pemilihan role. ADMIN dibuat melalui proses platform yang terkontrol. Plan langganan bukan role. PM, D1, D2, D3, agent AI, worker, pelanggan, dan karyawan sebagai record bisnis juga bukan role akun.

Request bisnis `USER` memerlukan session aktif, `role = USER`, dan tepat satu bisnis yang diverifikasi dari `owner_user_id`. Identifier dari body, query, header, local storage, atau prompt tidak dapat mengganti konteks tersebut.

Request `ADMIN` memerlukan session aktif dan `role = ADMIN`. Tindakan sensitif memerlukan konfirmasi eksplisit, reautentikasi bila disyaratkan, alasan, dan audit. ADMIN tidak otomatis menjadi pemilik bisnis pelanggan.

Dashboard ADMIN tidak menampilkan percakapan privat, record pelanggan, transaksi bisnis, dokumen unggahan, memori AI, kredensial, atau knowledge privat. Akses dukungan ke data privat memerlukan otorisasi eksplisit, scope terbatas, masa berlaku, pencabutan, dan audit. Tidak ada impersonasi tidak terbatas atau unrestricted customer-data RLS bypass.

Session dan claim legacy tidak boleh memulihkan role atau permissions yang sudah retired. Denial memakai error contract yang tidak mengungkap keberadaan objek bisnis lain.

[Isolasi bisnis](TENANT-ISOLATION.md) · [izin agent](AGENT-PERMISSIONS.md) · [kontrak otorisasi](../07-contracts/AUTHORIZATION.md)

[Daftar bagian](README.md)
