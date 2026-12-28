# FG-04 · STATE-MACHINES

SM-WSP-001 · Siklus interaksi workspace

```mermaid
stateDiagram-v2
    [*] --> unselected
    unselected --> active: valid
    unselected --> unselected: keanggotaan dicabut
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
