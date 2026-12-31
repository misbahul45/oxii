# FG-09 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-CAM-001 · Siklus interaksi marketing

```mermaid
stateDiagram-v2
    [*] --> proposed
    proposed --> draft: valid
    proposed --> proposed: biaya melebihi batas
    draft --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
