# Loop produk inti

OXII mengubah informasi usaha menjadi hasil yang dapat diperiksa melalui dua belas tahap. Pengguna tetap memegang keputusan yang memerlukan persetujuan.

```mermaid
flowchart LR
  A[Observe] --> B[Understand]
  B --> C[Diagnose]
  C --> D[Plan]
  D --> E[Propose]
  E --> F[Review]
  F --> G[Approve]
  G --> H[Execute]
  H --> I[Verify]
  I --> J[Measure]
  J --> K[Learn]
  K --> L[Adapt]
  L --> B
```

| Tahap | Tugas sistem | Hasil yang dapat diperiksa |
|---|---|---|
| OBSERVE | Kumpulkan profil usaha, katalog, pelanggan, pesanan, pembayaran, stok, procurement, transaksi keuangan, percakapan, dokumen unggahan, integrasi yang diizinkan, dan instruksi pengguna. | Observasi bersumber, bertanggal, terkait tenant, serta memiliki status kelengkapan dan reliabilitas. |
| UNDERSTAND | Bentuk konteks tenant yang memuat identitas usaha, jenis usaha, keadaan operasional, target, sumber daya, batas, riwayat, reliabilitas data, dan preferensi pengguna. | Ringkasan konteks dengan sumber serta bagian yang belum diketahui. |
| DIAGNOSE | Temukan hambatan operasional, risiko stok, perubahan penjualan dan pelanggan, anomali keuangan, peluang, data yang hilang, dan inkonsistensi. | Temuan yang terikat pada bukti, rentang waktu, dan tingkat kepastian. |
| PLAN | Susun tujuan, langkah, informasi dan tool yang dibutuhkan, dampak, biaya, risiko, batas, serta dependensi. | Rencana terstruktur yang dapat ditinjau. |
| PROPOSE | Ajukan tindakan dengan bukti, asumsi, manfaat, risiko, kebutuhan persetujuan, dan alternatif. | Usulan berversi yang dapat dibaca pengguna. |
| REVIEW | Izinkan pengguna memeriksa, bertanya, meminta klarifikasi, mengubah, menolak, atau meminta alternatif. | Revisi atau penolakan yang tetap terhubung ke versi asal. |
| APPROVE | Periksa aktor, izin, tenant, versi usulan, kewenangan, klasifikasi risiko tindakan, versi kebijakan, expiry, dan kebutuhan konfirmasi ulang. | Keputusan untuk payload dan versi yang tepat. |
| EXECUTE | Jalankan hanya tindakan yang lolos validasi dan otorisasi. | Hasil eksekusi dengan key idempotensi dan audit. |
| VERIFY | Baca kembali sumber otoritatif untuk memastikan efek yang diharapkan terjadi. | Status hasil yang menyebut sukses, gagal, atau belum diketahui. |
| MEASURE | Bandingkan outcome dengan target dan jendela ukur yang disepakati. | Selisih terukur beserta periode dan sumber. |
| LEARN | Simpan umpan balik, bukti hasil, dan keputusan reviewer. | Catatan pembelajaran yang tidak mengubah kebijakan aktif. |
| ADAPT | Ubah penyajian, rekomendasi, atau alur setelah perubahan ditinjau dan hasilnya dapat diukur. | Perubahan berversi dengan alasan, pemilik, dan indikator hasil. |

Jika bukti tidak cukup, sistem menyebutkan data yang hilang dan berhenti sebelum efek samping. Jika hasil eksekusi belum diketahui, sistem merekonsiliasi request ID sebelum mencoba ulang.

Tindakan kritis tetap menunggu persetujuan manusia. Pembelajaran tidak dapat mengubah kebijakan bisnis secara diam-diam.

[Flow lintas modul](../05-userflows/CROSS-MODULE-FLOWS.md) · [Kontrak otorisasi](../07-contracts/AUTHORIZATION.md)

[Daftar bagian](README.md)
