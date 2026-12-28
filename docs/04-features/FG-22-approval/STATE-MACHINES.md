# FG-22 · STATE-MACHINES

SM-APR-001 · Siklus interaksi approval

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> approved: valid
    pending --> pending: versi berubah saat ditinjau
    approved --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
