# FG-12 · STATE-MACHINES

SM-CUS-001 · Siklus interaksi customers

```mermaid
stateDiagram-v2
    [*] --> new
    new --> active: valid
    new --> new: kode pelanggan telah dipakai
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
