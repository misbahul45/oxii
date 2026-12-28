# Tracing

Trace membentang dari web request ke API, database/repository, job dispatcher, receiver, worker, tool adapter, provider, dan hasil. Setiap child span menyimpan durasi dan status, bukan konten sensitif.

Span penting: `auth.resolve_actor`, `tenant.authorize`, `service.command`, `repository.query`, `outbox.publish`, `job.claim`, `agent.node`, `tool.invoke`, `provider.request`, `approval.resume`, `outcome.evaluate`. Catat retry count, timeout class, status, schema/version, dan safe reference ID.

Sampling harus mempertahankan error, denial keamanan, dan job lama. Redaksi diterapkan sebelum exporter. Trace tidak menggantikan audit event untuk keputusan yang berdampak bisnis.

[Daftar bagian](README.md)
