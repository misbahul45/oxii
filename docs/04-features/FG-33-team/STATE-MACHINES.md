# FG-33 · STATE-MACHINES

SM-TEM-001 · Siklus interaksi team

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> invited: valid
    draft --> draft: penerima sudah menjadi anggota
    invited --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
