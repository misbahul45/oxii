# Rencana unit test

Setiap `BR-*` deterministik mendapatkan test design berisi ID `UT-*`, FG, REQ, rule, target, input, precondition, expected output/failure, boundary, mocking, fixture, prioritas, dan status.

Gunakan Arrange–Act–Assert, parameterized tests, equivalence partitioning, boundary values, decision tables, dan property-based test bila invariant dapat dinyatakan. Fokus awal: Money/Quantity, harga dan margin, stock availability/reservation, status order/payment, expiry dan hash approval, permission/policy, idempotency conflicts, timezone, KPI, serta rumus sandbox. Tambahkan role enum, single-business ownership, subscription transition, entitlement, atomic quota, dan direct USER confirmation dari [matriks regresi](../TWO-ROLE-REGRESSION-AND-E2E.md).

Mock hanya dependensi di luar boundary yang diuji. Jangan mock repository saat memverifikasi query, constraint, atau transaction behavior.

[Matriks cakupan](../TEST-COVERAGE-MATRIX.md)

[Pengujian](../README.md)
