# FG-03 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-ONB-001 · Siklus interaksi onboarding

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> confirmed: valid
    draft --> draft: target omzet negatif
    confirmed --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.
