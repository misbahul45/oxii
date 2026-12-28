# FG-37 · STATE-MACHINES

SM-BIL-001 · Siklus interaksi billing

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> calculated: valid
    pending --> pending: periode langganan tumpang tindih
    calculated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
