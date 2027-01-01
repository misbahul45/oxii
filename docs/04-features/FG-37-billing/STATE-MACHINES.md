# FG-37 · STATE-MACHINES

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

SM-BIL-001 · Siklus interaksi billing

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> calculated: valid
    pending --> pending: periode langganan tumpang tindih
    calculated --> [*]
```

Status ini menggambarkan alur pengguna. Nilai kolom penyimpanan mengikuti kontrak tabel.

- SM-PLN-001 · requested → verified jika Versi harga lama tetap dapat diaudit dan paket tidak mengubah peran. Jika gagal, tolak tanpa efek.

## SM-SUB-001 · Langganan

Masa uji TRIALING beralih ke PENDING_PAYMENT saat checkout. Verifikasi pembayaran yang cocok dengan faktur, jumlah, mata uang, dan periode mengaktifkan ACTIVE. Pembaruan gagal menjadi PAST_DUE. Paket menentukan GRACE_PERIOD dan batas EXPIRED. Pembayaran yang terverifikasi sebelum batas memulihkan ACTIVE.

Untuk pembatalan pada akhir periode, simpan `cancel_at_period_end=true` dan waktu permintaan di riwayat. Pertahankan `ACTIVE` atau `TRIALING` selama `start <= now < end`. Tolak perubahan yang berbenturan. Sejak `end`, pembacaan menampilkan `EXPIRED` dan pemeriksaan hak menolak akses tanpa menunggu pekerjaan latar. Permintaan pembatalan USER tidak memanggil transisi internal `CANCELED`.

Implementasi PM menjadwalkan pergantian paket aktif pada awal periode berikutnya. Aktivasi memerlukan pembayaran terverifikasi. Checkout yang belum dibayar tidak boleh memperoleh hak melalui `PAST_DUE` atau `CANCELED`. Periode kedaluwarsa tidak dapat diaktifkan kembali oleh pembayaran terlambat. Upgrade langsung dengan pelunasan selisih dan `GRACE_PERIOD` pada [graf sasaran](../../registry/state-machines.json) masih memerlukan kebijakan PAY.

- SM-PAY-001 · requested → verified jika Callback sah ganda atau terlambat tidak menggandakan pembayaran. Jika gagal, tolak tanpa efek.

- SM-MTR-001 · requested → verified jika Permintaan serentak tidak melampaui batas dan retry dihitung sekali. Jika gagal, tolak tanpa efek.
