# FG-31 · STATE-MACHINES

SM-INT-001 · Siklus interaksi integrations

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> connected: valid
    pending --> pending: penyedia meminta izin tulis
    connected --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
