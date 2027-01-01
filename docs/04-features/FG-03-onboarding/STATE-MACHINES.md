# FG-03 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-ONB-001 · Siklus interaksi onboarding

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> confirmed: valid
    draft --> draft: target omzet negatif
    confirmed --> draft: USER menyimpan perubahan profil secara manual
    confirmed --> confirmed: konfirmasi ulang
```

Profil awal dari FG-04 dapat berstatus `CONFIRMED`. Penyimpanan draf eksplisit mengubah status menjadi `IN_PROGRESS`. Konfirmasi mengembalikannya ke `CONFIRMED`. Membuka halaman tidak mengubah status. Perubahan dengan versi lama ditolak.
