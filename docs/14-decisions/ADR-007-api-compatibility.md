# ADR-007: Kompatibilitas API

**Status:** PROPOSED

## Konteks

`apps/web` dan `apps/api` dirilis terpisah. Klien web lama dapat berhadapan dengan API baru selama rollout.

## Keputusan yang diusulkan

OpenAPI menjadi sumber kontrak. Perubahan additive dirilis dahulu, caller dimigrasi dan diverifikasi, baru field/behavior lama dihapus setelah penggunaan dan versi rilis terbukti aman.

## Konsekuensi

Generate client dari OpenAPI, jangan edit generated files. `bun run generate:api -- --verify` harus lulus pada pemeriksaan kontrak. Breaking changes memakai version boundary yang eksplisit.

[Versioning](../07-contracts/VERSIONING.md)
