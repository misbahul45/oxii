# FG-13 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-PRD-001 · Siklus interaksi catalog

```mermaid
stateDiagram-v2
    [*] --> new
    new --> active: valid
    new --> new: SKU sudah digunakan
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
