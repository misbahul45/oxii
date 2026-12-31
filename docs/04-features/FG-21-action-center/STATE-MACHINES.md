# FG-21 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-ACT-001 · Siklus interaksi action-center

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> proposed: valid
    draft --> draft: harga usulan negatif
    proposed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
