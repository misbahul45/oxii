# Skema event

Envelope internal yang direncanakan:

```json
{
  "event_id": "uuid",
  "event_type": "inventory.reserved.v1",
  "schema_version": 1,
  "occurred_at": "2026-12-28T12:00:00Z",
  "tenant_id": "uuid",
  "actor_account_id": "uuid",
  "actor_role": "USER",
  "idempotency_key": "uuid",
  "aggregate_type": "stock_reservation",
  "aggregate_id": "uuid",
  "correlation_id": "uuid",
  "causation_id": "uuid",
  "payload": {}
}
```

Service pemilik aggregate menulis event outbox bersama perubahan aggregate dalam transaksi. `tenant_id` adalah representasi internal dari satu batas bisnis dan tidak pernah diambil sebagai otoritas dari input klien. `actor_role` hanya `ADMIN`, `USER`, atau `null` untuk event sistem. `idempotency_key` wajib untuk event yang dapat mengulang efek. Payload hanya berisi field yang dibutuhkan consumer. `event_id` tetap sama saat delivery diulang. Consumer menyimpan dedupe/checkpoint sebelum acknowledge dan memvalidasi ulang kepemilikan bisnis.

Versi `event_type` di suffix (`.v1`) menyatakan kontrak payload; `schema_version` memudahkan parsing internal. Tambah field secara additive. Breaking change membuat versi event baru dan periode dual-read yang ditetapkan.

[Event registry historis](EVENT-REGISTRY.md) · [skema penyedia](TWO-ROLE-PROVIDER-SCHEMAS.md)

[Daftar bagian](README.md)
