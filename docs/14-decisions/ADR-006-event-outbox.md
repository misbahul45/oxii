# ADR-006: Event outbox

**Status:** PROPOSED

## Konteks

Publikasi event langsung setelah transaksi dapat hilang bila proses mati setelah commit tetapi sebelum publish, atau dapat terbit walau transaksi rollback.

## Keputusan yang diusulkan

Tulis event outbox pada transaksi yang sama dengan aggregate mutation. Dispatcher menerbitkan event dengan delivery ID stabil. Consumer deduplikasi berdasarkan event ID.

## Konsekuensi

Outbox perlu retry, dead-letter/terminal failure visibility, retention, dan cleanup. Consumer harus idempotent. Event internal bukan source of truth untuk aggregate dan bukan webhook publik.

[Arsitektur event](../03-architecture/EVENT-ARCHITECTURE.md)
