# PHASE-EXIT-CRITERIA

Setiap fase memenuhi exit khusus berikut selain test dan security gate pada story. Project Manager menerima atau menolak bukti. Status phase tidak otomatis mengubah status feature.

| Fase | Bukti keluar khusus |
|---|---|
| 0 | Specs, owner, dependency, data contract, BDD dan test plans terhubung; migrasi PostgreSQL foundation reversible di schema test; metadata cocok; registry validator pass; blocker serta keputusan dicatat. |
| 1 | Signup/login, pemilihan tenant dan onboarding core dapat diulang; pemindahan dan pencabutan izin terotorisasi; test negatif cross-tenant lulus. |
| 2 | Order, reservation, release, payment, purchase receipt dan finance correction mengikuti transaksi; stok tidak minus; duplikasi ditolak; ledger sumber tunggal. |
| 3 | Metric definisi, waktu, status sumber dan revision tersimpan; agregasi dapat diulang dari record; snapshot membeku dengan source watermark. |
| 4 | Dokumen ditolak bila invalid; chunks mengacu versi sumber; retrieval tenant-bound; evidence dapat ditelusuri; retention dan deletion telah diuji. |
| 5 | Policy, proposal version, approval actor dan expiry divalidasi; replay tidak menggandakan side effect; setiap eksekusi punya audit dan outcome evidence. |
| 6 | Target biaya/margin punya aturan unit; kampanye tidak melewati budget; data kompetitor menyimpan sumber/waktu; simulator menghasilkan hasil deterministic. |
| 7 | Connection scope dapat dicabut; credential tidak tampil di client/log; import dedupe dan reconciliation idempotent; webhook signature dan retry diuji. |
| 8 | Personalization dapat di-override; hasil learning memerlukan review; subscription/usage konsisten; support/admin scope dan audit teruji. |
| 9 | Full quality gate, security, regression, accessibility, performance, observability dan recovery evidence tersedia. Critical risk ditutup atau diterima manager. |

Semua fase menuntut acceptance dan rejection path, tenant checks, API compatibility, dokumentasi yang tersinkron, serta risiko carry-over yang punya owner. Jangan menyatakan exit dari status draft saja.

[Daftar bagian](README.md)
