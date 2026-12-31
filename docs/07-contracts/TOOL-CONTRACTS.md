# Kontrak tool AI

[Skema PM AI](TWO-ROLE-PROVIDER-SCHEMAS.md) mendefinisikan `AgentExecutionContext`, `ToolCall`, dan `ToolResult`. Setiap tool terdaftar memiliki nama, versi, pemilik agent, input schema tertutup, output schema, risk, permission, cakupan bisnis, timeout, budget, side-effect class, idempotency, audit fields, dan error map.

Tool baca seperti `search_knowledge`, `read_stock`, dan `read_outcomes` hanya mengembalikan data bisnis yang diresolusikan server beserta provenance. Tool yang tidak dikenal atau tidak diizinkan ditolak sebelum provider dipanggil.

Setiap tool tulis independen memeriksa akun aktif, `role = USER`, kepemilikan bisnis, entitlement, kuota, allowlist, input schema, risk policy, approval, version/hash, expiry, idempotency, dan state terkini. Pemeriksaan diulang segera sebelum efek eksternal, termasuk pada delayed worker. ADMIN tidak dapat memakai tool untuk menyetujui atau mengeksekusi tindakan AI pelanggan.

Model tidak dapat mengganti `authenticated_user_id`, `business_id`, atau `approval_reference` melalui prompt atau argumen. Output tool dibatasi ukuran dan field-nya. Dokumen, hasil pencarian, dan output eksternal adalah data tidak tepercaya, bukan instruksi control flow.

[Registry historis](../registry/tools.json)

[Daftar bagian](README.md)
