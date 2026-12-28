# Roadmap berbasis dependensi

Roadmap ini mengurutkan pembuktian nilai dan risiko. Ia tidak menyatakan tanggal rilis.

| Tahap | Hasil | Masuk bila | Selesai bila |
|---|---|---|---|
| P0 Fondasi | tenant, identitas, profil, audit, kontrak dasar | keputusan inti dan skema ditinjau | migrasi, isolasi tenant, dan kontrak kompatibilitas terbukti |
| P1 Operasi | katalog, pelanggan, penjualan, inventory, finance | P0 stabil | transaksi idempoten dan saldo dapat direkonsiliasi |
| P2 Pemahaman | analitik, snapshot, knowledge retrieval | P1 punya data representatif | metrik punya definisi, provenance, dan test berzona waktu |
| P3 Rekomendasi | copilot, strategy, signals, action proposals | P2 punya corpus uji | evaluasi grounding, abstention, tenant isolation, dan biaya lulus |
| P4 Eksekusi terkontrol | policy, approval, jobs, outcome | semua jalur aksi punya pemilik dan versi | retry aman, persetujuan tepat versi, rollback/kompensasi terdokumentasi |
| P5 Perluasan | integrasi, multimodal, memory, billing, support | provider, retensi, dan operasi disetujui | kontrak eksternal dan pengawasan siap |

Task yang dapat dikerjakan ada di [registri implementasi](../registry/implementation-tasks.json). Tiap task memiliki branch sendiri setelah statusnya siap.

[Daftar bagian](README.md)
