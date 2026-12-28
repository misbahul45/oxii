# ADR-003: Batas modul API

**Status:** PROPOSED

## Konteks

Feature domain berbagi identitas dan operasi, tetapi aturan kepemilikan harus jelas agar service tidak membaca tabel lain dengan scope berbeda.

## Keputusan yang diusulkan

Organisasikan backend per feature dengan router tipis, domain service, repository tenant-scoped, schema transport, dan model yang dimiliki modul. Module lain berinteraksi melalui typed service boundary atau event.

## Alternatif

Satu service global atau repository global akan memudahkan import awal, tetapi menyebarkan aturan tenant/status dan mempersulit test behavior feature.

## Konsekuensi

Gunakan unique constraints untuk invariant akhir dan unit/integration tests pada boundary. Hindari siklus import serta penulisan tabel modul lain. Web dan API dirilis bersama melalui Vercel Services. Jaga kompatibilitas kontrak `/api/v1` saat deployment berpindah.

[Batas modul](../03-architecture/MODULE-BOUNDARIES.md)
