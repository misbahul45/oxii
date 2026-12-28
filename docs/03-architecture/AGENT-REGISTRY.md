# Registri agent

Registri menjadi allow-list. Status `PROPOSED` berarti belum boleh dipakai oleh traffic produk. Tiap entri harus menyebut tujuan, input/output schema, sumber konteks, tools, operasi yang dilarang, budget, handoff, fallback, dan evaluasi sebelum diaktifkan.

| ID | Agent | Batas pekerjaan | Akses | Gerbang aktivasi |
|---|---|---|---|---|
| AGT-AI-001 | `copilot` | menjawab pertanyaan usaha dari dokumen aktif | read-only knowledge | grounded answer, citation, abstention, cross-tenant test |
| AGT-AI-002 | `inventory_advisor` | merangkum risiko dan alternatif stok | read-only stok | hitung domain deterministik; tidak menulis reservasi/purchase order |
| AGT-AI-003 | `outcome_evaluator` | membandingkan hasil dengan target dan window | read-only hasil aksi dan metric | kontrak attribution, missing data, dan confidence diuji |

Semua entri tetap proposed sampai evaluasi lulus dan policy pemilik menyetujui capability. Model tidak dapat mengubah status registry.

[Daftar bagian](README.md)
