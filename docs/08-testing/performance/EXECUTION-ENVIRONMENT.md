# Lingkungan k6

Jalankan k6 pada Docker dev yang terisolasi. Target harus URL API lokal dalam compose network dan dataset sintetis. Endpoint provider LLM diarahkan ke mock; external billing, messaging, dan marketing tidak dipanggil.

Catat image ID, CPU/memory limits, jumlah replica, PostgreSQL pool, Redis config, QStash/local_test mode, env flag non-secret, commit, latency generator, dan waktu. Gunakan `local_test` hanya pada dev/test. Jangan memulai stock QStash host binary.

Jalankan smoke test workload sebelum load. Periksa readiness, pool headroom, dan reset state eksperimen. Hentikan bila ada ketidakcocokan environment dengan target dokumentasi.

[Strategi](K6-STRATEGY.md)
