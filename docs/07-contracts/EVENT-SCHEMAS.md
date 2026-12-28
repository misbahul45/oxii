# Skema event

Envelope internal yang direncanakan:

```json
{
  "event_id": "uuid",
  "event_type": "inventory.reserved.v1",
  "schema_version": 1,
  "occurred_at": "2026-12-28T12:00:00Z",
  "tenant_id": "uuid",
  "aggregate_type": "stock_reservation",
  "aggregate_id": "uuid",
  "correlation_id": "uuid",
  "causation_id": "uuid",
  "payload": {}
}
```

Owner menulis event outbox bersama perubahan aggregate dalam transaksi. Payload hanya berisi field yang dibutuhkan consumer. `event_id` tetap sama saat delivery diulang. Consumer menyimpan dedupe/checkpoint sebelum acknowledge.

Versi `event_type` di suffix (`.v1`) menyatakan kontrak payload; `schema_version` memudahkan parsing internal. Tambah field secara additive. Breaking change membuat versi event baru dan periode dual-read yang ditetapkan.

[Event registry](EVENT-REGISTRY.md)

[Daftar bagian](README.md)
