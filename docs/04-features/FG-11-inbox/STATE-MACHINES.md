# FG-11 · STATE-MACHINES

SM-INB-001 · Siklus interaksi inbox

```mermaid
stateDiagram-v2
    [*] --> unassigned
    unassigned --> linked: valid
    unassigned --> unassigned: nomor cocok dengan dua pelanggan
    linked --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
