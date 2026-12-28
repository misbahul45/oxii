# Event domain

Registry memberi satu ID stabil untuk setiap event yang direncanakan. Event hanya keluar setelah transaksi pemilik berhasil commit. Envelope minimal memuat `event_id`, `event_type`, `schema_version`, `occurred_at`, `tenant_id` bila berlaku, `aggregate_id`, `correlation_id`, `causation_id`, dan payload sesuai skema.

| Prefix | Keluarga event | Contoh ID |
|---|---|---|
| `EVT-SAL` | status penjualan | `EVT-SAL-001` |
| `EVT-INV` | reservasi dan mutasi inventory | `EVT-INV-001` |
| `EVT-FIN` | posting keuangan | `EVT-FIN-001` |
| `EVT-ANA` | hasil kalkulasi metrik | `EVT-ANA-001` |
| `EVT-APR` | keputusan persetujuan | `EVT-APR-001` |
| `EVT-EXE` | hasil eksekusi | `EVT-EXE-001` |
| `EVT-OUT` | evaluasi outcome | `EVT-OUT-001` |

Daftar lengkap dan nama event ada di [event registry](../registry/events.json). Event tidak boleh membawa secret, kredensial provider, konten tenant lain, atau payload file mentah. Consumer deduplikasi berdasarkan event ID dan menyimpan checkpoint bila pemrosesan perlu diulang.

[Daftar bagian](README.md)
