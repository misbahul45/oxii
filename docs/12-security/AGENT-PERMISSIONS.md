# Izin agent dan tool

Agent menerima capability eksplisit dari registry. Konteks prompt, output model, atau state checkpoint tidak memberi izin baru.

| Capability | Agent awal | Izin | Risiko | Syarat tambahan |
|---|---|---|---|---|
| `search_knowledge` | copilot | read tenant | sedang | filter tenant/status, limit, citations |
| `read_stock` | inventory advisor | read tenant | tinggi | snapshot timestamp, lokasi dan units jelas |
| `read_outcomes` | outcome evaluator | read tenant | sedang | target/window/source tersedia |
| tool tulis masa depan | belum terdaftar | deny by default | tinggi/kritis | owner role, policy, version/hash approval, idempotency, audit |

Sebelum dispatch tool, periksa agent status aktif, tenant, actor, tool allow-list, input schema, budget, risk, dan policy. Eksekusi mengulang authorization check pada domain service. Batasi output tool dan jangan izinkan model mengubah ID tenant atau approval identity.

[Registri](../registry/tools.json) · [arsitektur AI](../03-architecture/AI-ARCHITECTURE.md)

[Daftar bagian](README.md)
