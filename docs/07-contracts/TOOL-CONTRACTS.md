# Kontrak tool AI

Tool terdaftar memiliki ID/nama, owner agent, input schema closed, output schema, risk, permission, tenant scope, timeout, budget, side-effect class, idempotency, audit fields, dan error map.

Tool baca seperti `search_knowledge`, `read_stock`, dan `read_outcomes` hanya mengembalikan tenant-scoped data dan provenance. Tool yang tidak dikenal atau tidak diizinkan ditolak sebelum provider dipanggil. Tool tulis masa depan tidak diaktifkan hanya karena model memintanya; service memeriksa permission, policy, approval, versi/hash, dan idempotency secara terpisah.

Output tool dibatasi ukuran dan field-nya. Dokumen, hasil pencarian, dan output eksternal adalah data tidak tepercaya, bukan instruksi control flow.

[Registry](../registry/tools.json)

[Daftar bagian](README.md)
