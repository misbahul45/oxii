# Registri tool AI

| ID | Nama | Agent | Izin | Validasi tambahan |
|---|---|---|---|---|
| TOOL-AI-001 | `search_knowledge` | AGT-AI-001 | read tenant | versi aktif, permission pengguna, filter tenant, limit hasil |
| TOOL-AI-002 | `read_stock` | AGT-AI-002 | read tenant | produk/lokasi milik tenant, waktu snapshot, unit jelas |
| TOOL-AI-003 | `read_outcomes` | AGT-AI-003 | read tenant | aksi tenant, outcome window lengkap, sumber tersimpan |

Tool baca tidak dapat mengubah state. Tool tulis pada masa depan memerlukan identitas capability, schema input, hak per peran, risk class, policy, idempotency, audit, approval path, timeout, pembatasan output, dan test penolakan. Router tool tetap memeriksa caller dan tenant saat eksekusi.

[Tool contracts](../07-contracts/TOOL-CONTRACTS.md)

[Daftar bagian](README.md)
