# BUSINESS-RULES

## Cara menerapkan aturan

Service memeriksa input schema, tenant/actor, status objek, invariant domain, dan policy sebelum menulis. Database constraints melindungi invariant yang dapat dinyatakan secara relasional. Pelanggaran menghasilkan error stabil, rollback utuh, dan tidak menerbitkan event sukses.

Aturan di registry memiliki pola `guard → expected effect` dan daftar di bawah ini menandai kondisi penolakan. Bila penolakan berasal dari state stale, caller membaca state terbaru sebelum membuat command baru. Bila efek eksternal mungkin terjadi, statusnya `unknown` sampai reconciliation, bukan auto-retry.

## Aturan lintas domain

| Area | Syarat untuk commit | Hasil bila gagal |
|---|---|---|
| Identitas dan workspace | akun, verification/membership, actor, dan tenant context valid | tidak membuat state operasional dan tidak membocorkan keberadaan tenant |
| Katalog dan transaksi | unique key valid, jumlah sesuai unit, harga dihitung server | draft tetap utuh; tidak ada harga atau stok hasil tebakan |
| Penjualan dan stok | `requested_quantity <= available_quantity` pada commit serial; order dan reservation terkait konsisten | order tidak confirmed; reservation dan outbox tidak dibuat |
| Keuangan | reference unik dan status postable | return hasil idempoten atau conflict; tidak ada jurnal kedua |
| Analitik | definisi, sumber, timezone, dan window kompatibel | hasil unavailable/inconclusive; jangan tampilkan angka seolah lengkap |
| Proposal dan approval | actor berizin, versi/hash tepat, expiry dan policy valid | approval stale/expired; tidak ada execution job |
| Eksekusi | approval valid saat start, idempotency, ownership/lease valid | status unknown bila provider outcome tidak pasti; reconciliation dahulu |
| Knowledge dan AI | evidence aktif, tenant-scoped, citation valid | abstain atau minta human review; tidak ada tool tulis |
| Privasi | actor, purpose, consent, dan scope cocok | proses opsional dihentikan dan audit reason dicatat |

Rule ID detail tetap di [registry business-rules](../registry/business-rules.json). Jangan menurunkan guard dari contoh input tunggal; bandingkan nilai permintaan terhadap saldo dan policy yang aktif.

- **BR-PUB-001** · Jika tautan tujuan tidak tersedia, hentikan proses pada `public`. Jangan terbitkan `public_discovery.published.v1`.
- **BR-AUT-001** · Jika email sudah terdaftar, hentikan proses pada `anonymous`. Jangan terbitkan `authentication.pending_verification.v1`.
- **BR-ONB-001** · Jika target omzet negatif, hentikan proses pada `draft`. Jangan terbitkan `onboarding.confirmed.v1`.
- **BR-WSP-001** · Jika keanggotaan dicabut, hentikan proses pada `unselected`. Jangan terbitkan `workspace.active.v1`.
- **BR-CMD-001** · Jika periode terbalik, hentikan proses pada `idle`. Jangan terbitkan `command_center.visible.v1`.
- **BR-COP-001** · Jika dokumen rujukan sudah dicabut, hentikan proses pada `asked`. Jangan terbitkan `copilot.answered.v1`.
- **BR-STR-001** · Jika tenggat sudah lewat, hentikan proses pada `draft`. Jangan terbitkan `strategy.planned.v1`.
- **BR-MKT-001** · Jika sumber tidak diberikan, hentikan proses pada `draft`. Jangan terbitkan `market_intelligence.recorded.v1`.
- **BR-CAM-001** · Jika biaya melebihi batas, hentikan proses pada `proposed`. Jangan terbitkan `marketing.draft.v1`.
- **BR-SAL-001** · Jika stok hanya satu unit, hentikan proses pada `draft`. Jangan terbitkan `sales.confirmed.v1`.
- **BR-INB-001** · Jika nomor cocok dengan dua pelanggan, hentikan proses pada `unassigned`. Jangan terbitkan `inbox.linked.v1`.
- **BR-CUS-001** · Jika kode pelanggan telah dipakai, hentikan proses pada `new`. Jangan terbitkan `customers.active.v1`.
- **BR-PRD-001** · Jika SKU sudah digunakan, hentikan proses pada `new`. Jangan terbitkan `catalog.active.v1`.
- **BR-INV-001** · Jika stok telah dicadangkan pesanan lain, hentikan proses pada `available`. Jangan terbitkan `inventory.reserved.v1`.
- **BR-PUR-001** · Jika kuantitas bernilai nol, hentikan proses pada `draft`. Jangan terbitkan `procurement.ordered.v1`.
- **BR-FIN-001** · Jika referensi transaksi telah dibukukan, hentikan proses pada `draft`. Jangan terbitkan `finance.posted.v1`.
- **BR-ANA-001** · Jika zona waktu usaha belum ditetapkan, hentikan proses pada `pending`. Jangan terbitkan `analytics.computed.v1`.
- **BR-TWN-001** · Jika metrik berasal dari periode berbeda, hentikan proses pada `collecting`. Jangan terbitkan `digital_twin.frozen.v1`.
- **BR-SIM-001** · Jika biaya dasar tidak diketahui, hentikan proses pada `draft`. Jangan terbitkan `sandbox.simulated.v1`.
- **BR-SIG-001** · Jika periode pembanding kosong, hentikan proses pada `detected`. Jangan terbitkan `proactive_intelligence.reviewed.v1`.
- **BR-ACT-001** · Jika harga usulan negatif, hentikan proses pada `draft`. Jangan terbitkan `action_center.proposed.v1`.
- **BR-APR-001** · Jika versi berubah saat ditinjau, hentikan proses pada `pending`. Jangan terbitkan `approval.approved.v1`.
- **BR-EXE-001** · Jika persetujuan kedaluwarsa, hentikan proses pada `queued`. Jangan terbitkan `execution.completed.v1`.
- **BR-OUT-001** · Jika jendela pengukuran belum selesai, hentikan proses pada `waiting`. Jangan terbitkan `outcome.evaluated.v1`.
- **BR-MED-001** · Jika isi berkas berbeda dari tipe deklarasi, hentikan proses pada `received`. Jangan terbitkan `multimodal.previewed.v1`.
- **BR-KNO-001** · Jika dokumen sumber kosong, hentikan proses pada `draft`. Jangan terbitkan `knowledge.published.v1`.
- **BR-KGR-001** · Jika simpul tujuan sudah diarsipkan, hentikan proses pada `candidate`. Jangan terbitkan `knowledge_graph.verified.v1`.
- **BR-MEM-001** · Jika bukti tidak lagi tersedia, hentikan proses pada `candidate`. Jangan terbitkan `memory.confirmed.v1`.
- **BR-PER-001** · Jika kartu tidak diizinkan, hentikan proses pada `default`. Jangan terbitkan `personalization.customized.v1`.
- **BR-LRN-001** · Jika evaluasi belum lengkap, hentikan proses pada `draft`. Jangan terbitkan `learning.proposed.v1`.
- **BR-INT-001** · Jika penyedia meminta izin tulis, hentikan proses pada `pending`. Jangan terbitkan `integrations.connected.v1`.
- **BR-SYN-001** · Jika kolom SKU hilang, hentikan proses pada `uploaded`. Jangan terbitkan `import_sync.validated.v1`.
- **BR-TEM-001** · Jika penerima sudah menjadi anggota, hentikan proses pada `draft`. Jangan terbitkan `team.invited.v1`.
- **BR-POL-001** · Jika nilai ambang negatif, hentikan proses pada `draft`. Jangan terbitkan `automation_policy.active.v1`.
- **BR-NTF-001** · Jika pemberitahuan milik akun lain, hentikan proses pada `unread`. Jangan terbitkan `notifications.read.v1`.
- **BR-SEC-001** · Jika tujuan pemrosesan tidak dikenal, hentikan proses pada `granted`. Jangan terbitkan `settings_security.revoked.v1`.
- **BR-BIL-001** · Jika periode langganan tumpang tindih, hentikan proses pada `pending`. Jangan terbitkan `billing.calculated.v1`.
- **BR-SUP-001** · Jika lampiran mengandung rahasia, hentikan proses pada `new`. Jangan terbitkan `support.open.v1`.
- **BR-ADM-001** · Jika persetujuan pemilik tidak ada, hentikan proses pada `requested`. Jangan terbitkan `administration.reviewed.v1`.

[Daftar bagian](README.md)
