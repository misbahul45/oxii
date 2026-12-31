# Izin agent dan tool

Agent menerima capability eksplisit dari registry. Prompt, output model, dokumen, dan state checkpoint tidak memberi izin baru. Schema konteks dan result berada di [kontrak PM AI](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md).

## Konteks wajib

Server menerbitkan `AgentExecutionContext` dengan field berikut.

- `authenticated_user_id` dan `business_id` dari kepemilikan terverifikasi.
- `account_status`, `subscription_context`, dan `effective_entitlements`.
- `usage_context`, `correlation_id`, dan `execution_policy`.
- `approval_reference` bila tindakan memerlukan konfirmasi.

Model tidak dapat memilih bisnis lain melalui generated parameters. Retrieval, memory, graph, checkpoint, cache, tool execution, imported file, background task, dan outcome tracking memakai batas bisnis yang sama.

## Capability

| Capability | Agent awal | Izin | Risiko | Syarat tambahan |
|---|---|---|---|---|
| `search_knowledge` | Copilot | Baca bisnis sendiri | Sedang | Filter bisnis/status, limit, dan citations |
| `read_stock` | Inventory advisor | Baca bisnis sendiri | Tinggi | Snapshot timestamp, lokasi, dan unit jelas |
| `read_outcomes` | Outcome evaluator | Baca bisnis sendiri | Sedang | Target, window, dan source tersedia |
| Tool tulis | Hanya yang terdaftar | Deny by default | Tinggi/kritis | USER, entitlement, kuota, policy, confirmation, hash, idempotency, dan audit |

Sebelum dispatch, service memeriksa status agent, akun, role, bisnis, allowlist, input schema, budget, risk, entitlement, kuota, dan policy. Setiap tool tulis independen mengulang pemeriksaan tersebut pada domain service.

Konfirmasi dilakukan langsung oleh `USER` yang memiliki bisnis. Tidak ada routing approval berdasarkan hierarki karyawan. Agent tidak dapat menyetujui usulannya sendiri. ADMIN tidak dapat approve atau execute tindakan AI pelanggan melalui permissions platform.

Executor memeriksa ulang akun, kepemilikan, entitlement, kuota, policy, approval, version/hash, expiry, dan idempotency segera sebelum efek eksternal. Akun suspended, consent dicabut, atau entitlement dinonaktifkan menghentikan pending action. Hasil tidak pasti menjadi `unknown` dan direkonsiliasi sebelum retry.

Output tool dibatasi ukuran dan field-nya. Dokumen, hasil pencarian, dan output eksternal diperlakukan sebagai data tidak tepercaya.

[Registry historis](../registry/tools.json) · [arsitektur AI](../03-architecture/AI-ARCHITECTURE.md) · [kontrak tool](../07-contracts/TOOL-CONTRACTS.md)

[Daftar bagian](README.md)
