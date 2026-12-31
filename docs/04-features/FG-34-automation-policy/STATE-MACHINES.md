# FG-34 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-POL-001 · Siklus interaksi automation-policy

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> active: valid
    draft --> draft: nilai ambang negatif
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
