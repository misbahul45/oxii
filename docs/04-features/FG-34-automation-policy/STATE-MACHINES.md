# FG-34 · STATE-MACHINES

SM-POL-001 · Siklus interaksi automation-policy

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> active: valid
    draft --> draft: nilai ambang negatif
    active --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
