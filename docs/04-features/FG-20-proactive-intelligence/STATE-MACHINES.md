# FG-20 · STATE-MACHINES

SM-SIG-001 · Siklus interaksi proactive-intelligence

```mermaid
stateDiagram-v2
    [*] --> detected
    detected --> reviewed: valid
    detected --> detected: periode pembanding kosong
    reviewed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
