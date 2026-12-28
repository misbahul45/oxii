# ADR-004: AI mengusulkan, service dan manusia mengendalikan aksi

**Status:** PROPOSED

## Konteks

AI dapat membantu memahami bahasa dan merangkum data, tetapi output probabilistik tidak menjamin tenant scope, policy, atau integritas transaksi.

## Keputusan yang diusulkan

Pakai LLM untuk pekerjaan bahasa yang tidak deterministik. Gunakan domain service untuk arithmetic, authorization, state transition, policy evaluation, dan persistence. Aksi berisiko memakai proposal terstruktur, payload hash, policy, approval manusia, dan revalidation sebelum execute.

## Konsekuensi

Agent/tool terdaftar dengan closed input schema dan explicit capabilities. Retrieval menghasilkan versioned citations dan filter tenant. Prompt injection diperlakukan sebagai untrusted content. Aktivasi menunggu corpus eval, test permission, budget, observability, dan rollback.

[Arsitektur AI](../03-architecture/AI-ARCHITECTURE.md)
