# Privasi, tujuan pemrosesan, dan consent

Catat tujuan, kategori data, `account_id`, `business_id`, waktu pemberian, scope, dasar konfigurasi produk, versi notice, dan waktu pencabutan. Consent untuk fitur opsional tidak otomatis berlaku pada provider atau tujuan baru.

`USER` mengelola consent untuk akun dan bisnis sendiri. Konfigurasi platform oleh `ADMIN` tidak memberikan consent implisit untuk membaca atau memproses konten privat pelanggan. Akses dukungan tetap memerlukan otorisasi dan scope terpisah.

## Alur pencabutan

1. Autentikasi ulang `USER` yang berwenang.
2. Catat grant yang dicabut dan waktu efektif.
3. Hentikan pemrosesan baru dan pending action untuk purpose itu.
4. Invalidasi cache, retrieval index, memory turunan, dan checkpoint yang tidak boleh dipakai.
5. Jadwalkan retensi/penghapusan sesuai keputusan yang berlaku pada backup dan provider copy.
6. Tampilkan hasil, item yang tertunda, dan evidence audit.

Request ekspor atau penghapusan memverifikasi identitas dan cakupan bisnis terlebih dahulu. Request `ADMIN` tidak membuktikan kepemilikan data pelanggan. Jangan menghapus audit yang diperlukan untuk integrity sebelum kebijakan retensi diputuskan. Masa retensi belum ditetapkan. Lihat [open decisions](../00-discovery/OPEN-DECISIONS.md).

[Daftar bagian](README.md)
