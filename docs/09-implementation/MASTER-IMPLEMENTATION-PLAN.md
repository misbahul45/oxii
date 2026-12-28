# MASTER-IMPLEMENTATION-PLAN

## Batas rencana

Roadmap ini adalah urutan dependency, bukan janji tanggal. Tahap saat ini membolehkan dokumentasi dan database foundation. Fitur aplikasi tetap `NOT_STARTED` sampai Project Manager menerima fondasi dan task yang memenuhi DoR diberi assignment.

## Cara menjalankan roadmap

1. Pilih story/task canonical dari [registry](../registry/implementation-tasks.json) dan [features](../registry/features.json).
2. Periksa [dependency registry](../registry/dependencies.json) serta kesiapan provider. Bedakan hard dependency dari contract dependency.
3. Jalankan fase sekecil mungkin yang menghasilkan nilai dan mempunyai acceptance criteria lengkap.
4. Gunakan [exit gate per fase](PHASE-EXIT-CRITERIA.md). Fase dapat berisi workstream paralel saat kontrak provider sudah disepakati.
5. Masukkan test, rollback, security, docs dan evidence ke task yang sama.

Setiap domain memiliki owner role, data shape, kontrak, test plan dan branch target di registry. Perubahan canonical harus ditulis pada registry, bukan diduplikasi di roadmap.

[Daftar bagian](README.md)
