# ADR-005: Dispatch job

**Status:** PROPOSED

## Konteks

Produksi berjalan pada Vercel Functions tanpa worker persisten. Development lokal menguji jalur penerimaan bertanda tangan tanpa menjalankan binary QStash host.

## Keputusan yang diusulkan

Gunakan QStash untuk production job callbacks. Development/test menggunakan `JOB_DISPATCH_PROVIDER=local_test` pada signed receiver path. Provider `local_test` ditolak pada preview/production. Jangan menyatakan endpoint lokal loopback-only kecuali containment dibuktikan.

## Konsekuensi

Job disimpan dengan idempotency dan ownership/lease. Receiver memverifikasi signature. Server QStash lokal hanya berjalan di container terisolasi dengan publikasi loopback-only dan bukti containment langsung. Deployment tidak bergantung pada state filesystem atau proses Vercel yang hidup terus.

[Local dispatch](../../AGENTS.md)
