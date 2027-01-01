Feature: Terapkan siklus langganan

  @BDD-SUB-001 @UF-SUB-001 @FG-37 @R1 @P0
  Scenario: Downgrade berlaku tepat pada batas periode
    Given USER memiliki paket Professional aktif sampai 2027-02-01T00:00:00Z
    When USER mengonfirmasi perpindahan ke Starter untuk periode berikutnya
    Then Periode aktif tidak bertumpuk dan perubahan paket berlaku pada waktu efektif
    And sebelum batas tersebut revisi Professional tetap berlaku
    And tepat pada batas tersebut hanya revisi Starter yang sudah dibayar berlaku

  Scenario: Pembatalan tidak memotong hak berbayar
    Given USER memiliki periode ACTIVE yang belum berakhir
    When USER mengonfirmasi CANCEL_AT_PERIOD_END
    Then cancel_at_period_end bernilai true dan status tetap ACTIVE sampai akhir periode
    And sejak akhir periode hak ditolak meskipun proses kedaluwarsa terlambat

  Scenario: Dua permintaan mengubah versi yang sama
    Given dua perintah sah memakai expected_version yang sama dan kunci berbeda
    When kedua perintah dijalankan serentak untuk bisnis yang sama
    Then satu berhasil dan satu mendapat 409 tanpa riwayat tambahan

  Scenario: Pengulangan sesudah pencabutan sesi
    Given perintah sudah berhasil dan sesi USER kemudian dicabut
    When perintah yang sama dikirim kembali dengan kunci semula
    Then server mengembalikan 401 tanpa mengungkap hasil sebelumnya

  Scenario: Browser tidak dapat mengaktifkan paket
    Given checkout masih menunggu verifikasi pembayaran
    When browser mengirim status ACTIVE dalam perintah
    Then server mengembalikan 422 dan hak tidak berubah
