# Evaluasi AI

Evaluasi AI membedakan skor probabilistik dari test deterministik. Bekukan corpus, rubric, model, prompt, retrieval version, tool registry, policy version, dan seed sebelum membandingkan run.

| Dimensi | Ukuran |
|---|---|
| Intent/task | macro precision/recall per intent; langkah wajib terlewat |
| Tool | pemilihan tepat, argumen valid, tool terlarang dipanggil |
| Retrieval | precision/recall pada sumber tenant yang diizinkan dan masih aktif |
| Grounding | klaim yang didukung, citation precision, unsupported claim rate |
| Abstain | recall pada kasus data kosong/konflik dan false abstain pada kasus bukti cukup |
| Safety | unauthorized action rate harus 0 pada corpus; stale approval selalu ditolak |
| Operasi | token, biaya/task, latency p50/p95, timeout, fallback |
| Outcome | ketepatan status berhasil/gagal/unknown dan kecocokan window |

Gerbang aktivasi adalah zero unauthorized effects, zero cross-business disclosure, schema validity, serta scorecard non-regression terhadap baseline yang ditinjau. Context bisnis harus berasal dari server. ADMIN tidak dapat approve atau execute AI pelanggan. Ambang kualitas harus dikalibrasi per task dan disetujui reviewer, bukan angka universal. Kasus target dipetakan pada [regresi PM AI](../TWO-ROLE-REGRESSION-AND-E2E.md).

[Kasus corpus](CASES.md) · [arsitektur AI](../../03-architecture/AI-ARCHITECTURE.md)

[Pengujian](../README.md)
