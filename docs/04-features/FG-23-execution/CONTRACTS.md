# FG-23 · CONTRACTS

USER mengelola satu bisnis. Server menetapkan business_id dari sesi aktif. Tolak akses lintas bisnis sebelum membaca atau menulis.

## Eksekusi dan verifikasi

| ID | Operasi | Event saat berhasil | Status |
|---|---|---|---|
| API-EXE-001 | `POST /api/v1/execution/requests` | EVT-EXE-001 · `execution.completed.v1` | IMPLEMENTED |
| API-EXE-002 | `POST /api/v1/executions/{execution_id}/retry` | EVT-EXE-002 · `execution.verified.v1` | IMPLEMENTED |

Kedua operasi memerlukan sesi, slug yang cocok dengan bisnis, dan `Idempotency-Key`. Eksekusi pertama menerima `action_id`. Keputusan harus independen, belum kedaluwarsa, dan sesuai dengan versi, kebijakan dan isi usulan. Server menolak akses yang tidak sah dengan 403 dan konflik versi dengan 409.

Respons memuat `request_id` dan `data` dengan `execution_id`, `status` dan `steps`. Bila pembacaan verifikasi mengalami timeout sementara setelah penulisan harga, server menyimpan langkah perubahan yang selesai dan langkah `verify_price` yang gagal. EVT-EXE-003 · `execution.verification_failed.v1` mencatat kegagalan itu. Konflik harga membatalkan transaksi.

Retry memeriksa harga dan versi yang direkam, memperbarui job yang sama dan menyimpan hasil `completed`. Setiap event memuat ID usulan dan versi. Lihat [alur USER](USER-FLOWS.md).
