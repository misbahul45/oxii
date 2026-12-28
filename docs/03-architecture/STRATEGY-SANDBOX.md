# Sandbox strategi

Scenario menyimpan `snapshot_id`, asumsi perubahan, parameter, model/rumus yang digunakan, hasil, dan versi kalkulasi. Input tidak dapat menulis objek live. Hasil membawa peringatan untuk biaya dasar atau data yang tidak diketahui.

Untuk simulasi kenaikan harga, service menghitung dari harga dan biaya sumber yang dipilih; LLM boleh menjelaskan hasil namun tidak menghitung nominal otoritatif. Hasil mencakup baseline, scenario, delta nominal/persen, periode, dan asumsi. Simpan idempotent pada tenant dan scenario key.

Promosi scenario menjadi proposal membuat objek proposal baru. Approval scenario tidak otomatis mengizinkan perubahan harga aktif.

[Daftar bagian](README.md)
