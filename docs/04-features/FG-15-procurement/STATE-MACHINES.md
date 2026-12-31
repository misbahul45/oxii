# FG-15 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-PUR-001 · Siklus interaksi procurement

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> ordered: valid
    draft --> draft: kuantitas bernilai nol
    ordered --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
