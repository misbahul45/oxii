@FG-16
Feature: membukukan pengeluaran Rp25000

  @BDD-FIN-001 @UF-FIN-001 @positive @e2e @R1 @P0
  Scenario: membukukan pengeluaran Rp25000
    Given bendahara memiliki izin dan prasyarat yang valid
    When bendahara membukukan pengeluaran Rp25000
    Then saldo akun berkurang tepat Rp25000

  @BDD-FIN-002 @UF-FIN-001 @negative @boundary @R1 @P0
  Scenario: referensi transaksi telah dibukukan
    Given bendahara mencoba membukukan pengeluaran Rp25000
    And referensi transaksi telah dibukukan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-FIN-003 @UF-FIN-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given bendahara tidak berwenang untuk objek atau tenant yang diminta
    When bendahara membukukan pengeluaran Rp25000
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-FIN-004 @UF-FIN-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi membukukan pengeluaran Rp25000 diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-FIN-005 @UF-FIN-001 @concurrency @idempotency @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then hanya satu transaksi tercatat untuk satu Idempotency-Key

  @BDD-FIN-006 @UF-FIN-002 @positive @R1 @P0
  Scenario: mencatat pemasukan usaha
    Given bendahara memiliki izin dan prasyarat yang valid
    When bendahara mencatat pemasukan usaha
    Then akun, nilai, mata uang, tanggal efektif, dan kategori tercatat di ledger

  @BDD-FIN-007 @UF-FIN-002 @negative @boundary @recovery @R1 @P0
  Scenario: nilai tidak positif atau mata uang tidak didukung
    Given bendahara mencoba mencatat pemasukan usaha
    And nilai tidak positif atau mata uang tidak didukung
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
