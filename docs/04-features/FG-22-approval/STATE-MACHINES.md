# FG-22 · STATE-MACHINES

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

SM-APR-001 · Siklus keputusan approval

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> approved: USER mengonfirmasi payload valid
    pending --> rejected: USER menolak atau meminta revisi
    pending --> canceled: USER membatalkan
    pending --> expired: masa berlaku berakhir
    approved --> pending: payload berubah sebelum eksekusi
    approved --> canceled: USER membatalkan sebelum eksekusi
    approved --> expired: masa berlaku berakhir sebelum eksekusi
    approved --> [*]: diserahkan ke boundary eksekusi FG-23
    rejected --> [*]
    canceled --> [*]
    expired --> [*]
```

Status ini menggambarkan keputusan logis. Nilai kolom penyimpanan mengikuti kontrak tabel. Boundary eksekusi FG-23 memvalidasi ulang identitas USER, status akun, kebijakan, payload, dan idempotensi. Pencatatan hasil serta verifikasi outcome mengikuti kontrak FG-23 dan FG-24 sebelum status sukses ditampilkan.
