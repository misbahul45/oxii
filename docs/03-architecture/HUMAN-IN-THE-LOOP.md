# Persetujuan manusia

Langkah berisiko menjeda workflow dan menerbitkan proposal yang dapat dibaca. Tampilan review menunjukkan tenant, target, dampak, bukti, asumsi, risiko, versi, hash ringkas, dan waktu kedaluwarsa.

Menurut [ADR-008](TWO-ROLE-SAAS-ARCHITECTURE.md), USER pemilik bisnis mengonfirmasi atau menolak versi dan hash yang ditampilkan. Server memeriksa kepemilikan, status akun, langganan, kuota, kebijakan, autentikasi ulang sesuai risiko dan masa berlaku. AI tidak dapat mengonfirmasi usulannya dan ADMIN tidak dapat mewakili USER. Perubahan material membuat versi baru dan membatalkan approval lama. Penolakan atau revisi tidak memicu executor.

Setelah approve, workflow melanjutkan eksekusi dengan keputusan yang tersimpan. Jika policy atau izin berubah, executor menolak dan mencatat alasan. Lihat [kontrak otorisasi](../07-contracts/TWO-ROLE-PROVIDER-SCHEMAS.md).

[Daftar bagian](README.md)
