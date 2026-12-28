# AUDIT

`audit_logs` yang ada mencatat tenant, aktor opsional, action, resource type/id, metadata JSONB dan waktu. Pola akses utama adalah tenant berdasarkan waktu terbaru serta pencarian resource; indeks tenant/waktu telah tersedia.

Audit bersifat append-only. Role aplikasi tidak diberi izin UPDATE atau DELETE setelah model role DB dipisah. Payload menyimpan kode/ID dan ringkasan yang diperlukan, tanpa token, password, kredensial, atau salinan isi dokumen. Catat actor, tenant, target, alasan, request id, hasil kebijakan dan waktu UTC untuk perubahan sensitif.

Audit tidak menggantikan status domain atau event outbox. `administrative_actions` DESIGN_ONLY khusus tindakan platform dengan grant support terbatas; alur tersebut harus menulis audit domain yang sama di satu batas transaksi.

[Daftar bagian](README.md)
