# FG-07 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-STR-001 · Siklus interaksi strategy

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> planned: valid
    draft --> draft: tenggat sudah lewat
    planned --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
