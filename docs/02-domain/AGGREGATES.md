# Batas aggregate

| Aggregate root | Invarian di dalam batas | Operasi inti |
|---|---|---|
| Order | tenant, baris, harga snapshot, total, dan status konsisten | create draft, confirm, fulfill, cancel |
| StockBalance | saldo fisik tidak negatif dan reservasi tidak melebihi saldo | reserve, release, consume, receive |
| FinancialTransaction | nominal, jenis, referensi unik, dan status posting konsisten | draft, post once, reverse with reference |
| DocumentVersion | satu versi immutable memiliki sumber dan status publish | create revision, publish, revoke |
| ActionProposal | versi monotonik dan hash payload berubah saat isi material berubah | propose, revise, submit for approval |
| ApprovalDecision | keputusan merujuk satu versi dan satu hash | approve, reject, request revision, expire |
| JobExecution | satu idempotency key mengidentifikasi satu aksi dan hasil | enqueue, claim lease, execute, reconcile |
| MetricSnapshot | definisi versi, timezone, window dan sumber tetap diketahui | compute, freeze, supersede |

Jangan menempatkan aggregate yang sering berubah dalam satu transaksi panjang. Gunakan event/outbox setelah commit untuk pekerjaan lanjutan.

[Daftar bagian](README.md)
