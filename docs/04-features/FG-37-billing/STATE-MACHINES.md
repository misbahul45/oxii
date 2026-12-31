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

Masa uji TRIALING beralih ke PENDING_PAYMENT saat checkout. Verifikasi pembayaran yang cocok dengan faktur, jumlah, mata uang, dan periode mengaktifkan ACTIVE. Pembaruan gagal menjadi PAST_DUE. Paket menentukan GRACE_PERIOD dan batas EXPIRED. Pembayaran yang terverifikasi sebelum batas memulihkan ACTIVE. CANCELED menghentikan perpanjangan, lalu EXPIRED mengakhiri hak pada akhir periode yang telah dibayar.

Upgrade berlaku setelah pelunasan selisih. Downgrade berlaku pada awal periode berikut. Kunci baris langganan dan cek versi sebelum menulis riwayat. Abaikan callback duplikat atau periode lama. Periode yang kedaluwarsa tidak dapat diaktifkan kembali oleh callback terlambat. Lihat [graf transisi](../../registry/state-machines.json).

- SM-PAY-001 · requested → verified jika Callback sah ganda atau terlambat tidak menggandakan pembayaran. Jika gagal, tolak tanpa efek.

- SM-MTR-001 · requested → verified jika Permintaan serentak tidak melampaui batas dan retry dihitung sekali. Jika gagal, tolak tanpa efek.
