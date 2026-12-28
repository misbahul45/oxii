# Privasi, tujuan pemrosesan, dan consent

Catat tujuan, kategori data, actor, tenant, waktu pemberian, scope, dasar konfigurasi produk, versi notice, dan waktu pencabutan. Consent untuk fitur opsional tidak otomatis berlaku pada provider atau tujuan baru.

## Alur pencabutan

1. Autentikasi ulang actor yang berwenang.
2. Catat grant yang dicabut dan waktu efektif.
3. Hentikan pemrosesan baru untuk purpose itu.
4. Invalidasi cache, retrieval index, dan checkpoint yang tidak boleh dipakai.
5. Jadwalkan retensi/penghapusan sesuai keputusan yang berlaku pada backup/provider copy.
6. Tampilkan hasil, item yang tertunda, dan evidence audit.

Request ekspor atau penghapusan memverifikasi identitas dan cakupan tenant terlebih dahulu. Jangan menghapus audit yang diperlukan untuk integrity sebelum kebijakan retensi diputuskan. Masa retensi belum ditetapkan; lihat [open decisions](../00-discovery/OPEN-DECISIONS.md).

[Daftar bagian](README.md)
