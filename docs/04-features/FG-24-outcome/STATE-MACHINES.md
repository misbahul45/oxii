# FG-24 · STATE-MACHINES

SM-OUT-001 · Siklus interaksi outcome

```mermaid
stateDiagram-v2
    [*] --> waiting
    waiting --> evaluated: valid
    waiting --> waiting: jendela pengukuran belum selesai
    evaluated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
