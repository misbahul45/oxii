# FG-22 · HUMAN-IN-THE-LOOP AND APPROVAL

USER mengonfirmasi payload sendiri. Risiko tinggi memerlukan autentikasi ulang. Otorisasi independen eksternal tetap wajib.

Sebagai USER, saya ingin meninjau usulan AI lalu mengonfirmasi atau menolak payload yang ditampilkan, agar keputusan terikat pada identitas USER, versi payload, dan kebijakan yang diperiksa.

AI mengusulkan tindakan tanpa efek eksternal. USER meninjau kartu persetujuan dan mengambil keputusan. Sistem memvalidasi kebijakan serta payload, mengeksekusi hanya ketika berwenang, mencatat hasil, dan memverifikasi outcome. ADMIN tidak dapat mengonfirmasi tindakan USER melalui hak platform.

**Fase:** 5 · **Prioritas:** P0 · **Status:** spesifikasi draft

[Spesifikasi](PRODUCT-SPEC.md) · [Alur](USER-FLOWS.md) · [Aturan](BUSINESS-RULES.md) · [Kriteria](ACCEPTANCE-CRITERIA.md) · [BDD](bdd/core.feature) · [Dependensi](DEPENDENCIES.md) · [Rencana](IMPLEMENTATION-PLAN.md) · [Uji](TEST-PLAN.md)
