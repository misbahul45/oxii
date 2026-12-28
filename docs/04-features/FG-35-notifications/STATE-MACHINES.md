# FG-35 · STATE-MACHINES

SM-NTF-001 · Siklus interaksi notifications

```mermaid
stateDiagram-v2
    [*] --> unread
    unread --> read: valid
    unread --> unread: pemberitahuan milik akun lain
    read --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
