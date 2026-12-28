# Pertanyaan terbuka

- Apakah metadata OpenAPI `GET /ready` yang benar adalah `ready_check` atau kontrak lama? Tinjau HEAD dan OpenAPI canonical sebelum memperbarui client.
- Siapa pemilik dan role DB runtime produksi untuk tabel RLS? Apakah role itu non-owner dan `NOBYPASSRLS`?
- Di mana service session menetapkan tenant GUC setelah otorisasi dan bagaimana worker memperoleh tenant yang diverifikasi?
- Berapa retensi audit, percakapan, dokumen, import dan memory per tujuan?
- Kapan saldo persediaan memerlukan lokasi/gudang dan kapan tabel lokasi dapat masuk schema?
- Apakah pembayaran parsial, refund dan pencatatan kas memerlukan alokasi sebelum fitur sales/finance dimulai?
- Untuk fitur yang butuh koneksi eksternal, provider dan credential boundary mana yang disetujui?

Jangan menahan pekerjaan independen karena pertanyaan terbuka. Pemilik keputusan dan dampak wajib masuk ke task yang bergantung padanya.
