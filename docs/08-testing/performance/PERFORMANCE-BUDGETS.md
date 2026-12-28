# Budget performa awal

| Operasi | Target awal p95 | p99 | Status |
|---|---:|---:|---|
| simple read | ≤300 ms | ukur dan laporkan baseline | hipotesis, belum tervalidasi |
| standard write | ≤500 ms | ukur dan laporkan baseline | hipotesis, belum tervalidasi |
| dashboard | ≤1,000 ms | ukur dan laporkan baseline | hipotesis, belum tervalidasi |
| job submission | ≤500 ms | ukur dan laporkan baseline | hipotesis, belum tervalidasi |
| unexpected HTTP error | <1% | tidak relevan | hipotesis, klasifikasikan expected 4xx terpisah |

Business correctness punya gerbang nol toleransi: zero cross-tenant exposure, zero duplicate financial effects, zero unintended negative inventory, zero unauthorized execution. Kriteria itu tetap berlaku saat throughput tinggi.

Validasi budget setelah tiga run baseline identik. Catat dataset, hardware/limit container, pool, cache warm/cold, dan confidence. Jangan menetapkan SLO layanan dari mesin developer.

Untuk setiap workload rekam p50, p95, dan p99 beserta jumlah sampel. Saat baseline pertama, p50 dan p99 adalah hasil observasi tanpa threshold. P95 menggunakan hipotesis tabel sampai Product/Engineering Owner menyetujui target berdasar data.

[Metrik](METRICS.md)
