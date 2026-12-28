# Persetujuan manusia

Langkah berisiko menjeda workflow dan menerbitkan proposal yang dapat dibaca. Tampilan review menunjukkan tenant, target, dampak, bukti, asumsi, risiko, versi, hash ringkas, dan waktu kedaluwarsa.

Penyetuju mengirim keputusan atas versi/hash yang ditampilkan. Server memeriksa membership, role, separation of duties, policy, status, dan expiry dalam transaksi. Perubahan material membuat versi baru dan membatalkan approval lama. Penolakan atau revisi tidak memicu executor.

Setelah approve, workflow melanjutkan eksekusi dengan keputusan yang tersimpan. Jika policy atau izin berubah, executor menolak dan mencatat alasan. Lihat [kontrak otorisasi](../07-contracts/AUTHORIZATION.md).

[Daftar bagian](README.md)
