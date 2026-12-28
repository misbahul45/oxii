# Siklus job

```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running: claim dengan lease
  running --> succeeded: hasil tersimpan
  running --> retry_wait: kegagalan sementara aman
  retry_wait --> queued: jadwal retry
  running --> failed: gagal permanen
  running --> unknown: provider tidak memberi kepastian
  unknown --> succeeded: rekonsiliasi menemukan hasil
  unknown --> queued: aman diulang setelah rekonsiliasi
  queued --> cancelled: pembatalan sebelum efek
```

Job memiliki tenant, jenis aksi, referensi entitas, idempotency key, `attempt`, `max_attempts`, correlation ID, dan owner lease. Claim memakai transaksi singkat. Pemrosesan eksternal berjalan tanpa lock panjang. Penyelesaian memeriksa ulang token lease.

Retry hanya berlaku untuk kegagalan transient yang aman. Timeout setelah provider mungkin menjalankan aksi menghasilkan `unknown`, bukan `failed`; sistem harus merekonsiliasi sebelum mengirim ulang. Lihat [job contracts](../07-contracts/JOB-CONTRACTS.md).

[Daftar bagian](README.md)
