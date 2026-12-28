# Siklus pembelajaran tertutup

Pembelajaran memakai hasil terukur untuk mengusulkan hipotesis, bukan untuk mengubah policy secara otomatis.

1. Simpan target dan baseline sebelum eksekusi.
2. Kumpulkan hasil dengan window, sumber, dan status missingness.
3. Bandingkan hasil dengan target memakai perhitungan deterministik.
4. Catat feedback manusia sebagai evidence terpisah dari outcome terukur.
5. Bentuk hipotesis dan jalankan evaluasi offline pada corpus tetap.
6. Tinjau perubahan, dampak negatif, bias cohort, biaya, dan rollback.
7. Terbitkan versi policy hanya setelah approval berwenang.

Catat model, prompt, retrieval, tool registry, dataset, dan policy version pada tiap evaluasi. Jangan melatih atau mengubah perilaku produksi dari satu tenant tanpa izin dan review.

[Daftar bagian](README.md)
