# OXII · TRACEABILITY

Mulai dari requirements → features → user-stories → user-flows → pages → business-rules → state-machines → database-tables → api-contracts → events → bdd-scenarios → test-cases → implementation-tasks → branch → evidence. Registri JSON adalah sumber hubungan; dokumen fitur menjelaskan hasil bisnis dan kontraknya. Bukti kosong berarti belum diverifikasi.

Jaga ID yang sudah diterbitkan tetap stabil. Jika arti suatu relasi keliru, perbaiki target yang salah dan seluruh dokumen yang memakai relasi tersebut. Tambah ID baru hanya bila produk memang membutuhkan objek yang belum tercatat. R1–R4 menyatakan tier rilis kapabilitas; `scope` menyatakan status penyampaian yang terpisah.

Validator memeriksa ID duplikat, referensi feature/flow/story/requirement, dependency cycle, scope dan tier kapabilitas, kecocokan rute dengan page, kelengkapan dokumen fitur, ID API/event/test pada dokumen, tag Gherkin release/prioritas, expected result terhadap Then, serta tautan Markdown.

Jalankan `apps/api/.venv/bin/python docs/registry/validate.py` dari `/workspace` di kontainer API.
