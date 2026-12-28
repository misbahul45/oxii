# Keputusan produk yang masih terbuka

Keputusan berikut mengubah aturan lintas fitur. Jangan menyimpulkannya dari nilai contoh pada fixture.

| ID | Pertanyaan | Pemilik | Dampak bila belum diputuskan |
|---|---|---|---|
| OD-001 | Berapa masa retensi data bisnis, berkas, log, dan memori AI? | Product Manager + Privacy | fitur ekspor, hapus, dan log tidak dapat menentukan tanggal akhir |
| OD-002 | Apakah satu usaha memiliki beberapa cabang atau gudang pada rilis awal? | Product Manager + Domain Owner | model stok dan cakupan laporan bisa berubah |
| OD-003 | Peran mana yang dapat menyetujui nominal di atas ambang? | Product Manager + Security | tindakan berisiko tidak boleh dieksekusi otomatis |
| OD-004 | Berapa lama persetujuan berlaku dan kapan perubahan dianggap material? | Product Manager + Domain Owner | executor harus menolak versi lama sampai aturan disahkan |
| OD-005 | Zona waktu bisnis berasal dari mana dan siapa yang boleh mengubahnya? | Product Manager | metrik harian harus tetap berstatus belum tersedia |
| OD-006 | Model dan penyedia AI mana yang boleh memproses data usaha? | Product Manager + Security | provider tidak boleh dipilih berdasarkan ketersediaan semata |
| OD-007 | Data apa yang boleh dikirim ke integrasi eksternal? | Product Manager + Security | koneksi hanya boleh membaca metadata minimumnya |

Setiap keputusan memerlukan alasan, alternatif, pemilik, tanggal, dan status. Pindahkan keputusan tertutup ke ADR, jangan menghapus jejak pertanyaannya.

[Daftar bagian](README.md)
