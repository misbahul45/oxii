# Kontrak otorisasi

[Skema penyedia dua peran](TWO-ROLE-PROVIDER-SCHEMAS.md) adalah acuan kanonik untuk konteks dan payload. API memeriksa session, `AccountRole`, status akun, kepemilikan bisnis, state/version, entitlement, kuota, dan policy sebelum membuka atau mengubah resource.

| Jenis aksi | `USER` | `ADMIN` |
|---|---|---|
| Baca bisnis | Seluruh modul pada bisnis sendiri sesuai entitlement | Metadata platform saja, bukan konten privat pelanggan |
| Ubah data bisnis | Bisnis sendiri dengan input, version, dan idempotency valid | Tidak melalui permissions administrasi biasa |
| Kelola akun dan platform | Akun dan keamanan sendiri | User, plan, subscription, usage, support, setting, dan health |
| Konfirmasi tindakan AI | Keputusan langsung pada proposal bisnis sendiri dengan reautentikasi bila disyaratkan | Tidak dapat menyetujui tindakan AI pelanggan |
| Eksekusi tindakan AI | Service setelah approval, policy, entitlement, kuota, hash, dan expiry valid | Tidak dapat mengeksekusi tindakan AI pelanggan |
| Dukungan | Tiket untuk bisnis sendiri | Tiket platform dan grant privat yang eksplisit, terbatas, dan diaudit |
| Langganan | Lihat dan checkout untuk bisnis sendiri | Penyesuaian dengan alasan, reautentikasi, history, dan audit |

Request bisnis `USER` mengikuti urutan berikut.

1. Server memvalidasi session dan status akun.
2. Server memastikan `role = USER`.
3. Server menyelesaikan tepat satu bisnis dan memvalidasi `owner_user_id`.
4. Server menetapkan konteks isolasi database.
5. Service memeriksa entitlement, kuota, domain policy, dan approval bila berlaku.
6. Service mencatat hasil, usage, dan audit dalam batas transaksi yang sesuai.

Request `ADMIN` memvalidasi session, status akun, dan `role = ADMIN` sebelum operasi platform. Setiap tindakan sensitif memerlukan konfirmasi eksplisit, alasan, dan audit. ADMIN tidak otomatis menjadi pemilik bisnis pelanggan atau bypass RLS.

Agent output, prompt, checkpoint, hidden navigation, local storage, dan identifier dari klien bukan authorization evidence. Session lama tidak boleh memulihkan role atau permissions yang sudah retired. Tool service mengulangi pemeriksaan pada setiap call dan segera sebelum efek eksternal.

[Matriks keamanan](../12-security/ACCESS-CONTROL.md)

[Daftar bagian](README.md)
