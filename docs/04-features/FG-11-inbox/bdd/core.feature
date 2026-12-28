@FG-11
Feature: menautkan percakapan ke pelanggan

  @BDD-INB-001 @UF-INB-001 @positive @e2e @R1 @P0
  Scenario: menautkan percakapan ke pelanggan
    Given staf penjualan memiliki izin dan prasyarat yang valid
    When staf penjualan menautkan percakapan ke pelanggan
    Then riwayat tampil pada satu pelanggan yang dipilih

  @BDD-INB-002 @UF-INB-001 @negative @boundary @R1 @P0
  Scenario: nomor cocok dengan dua pelanggan
    Given staf penjualan mencoba menautkan percakapan ke pelanggan
    And nomor cocok dengan dua pelanggan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-INB-003 @UF-INB-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given staf penjualan tidak berwenang untuk objek atau tenant yang diminta
    When staf penjualan menautkan percakapan ke pelanggan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-INB-004 @UF-INB-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menautkan percakapan ke pelanggan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-INB-005 @UF-INB-002 @positive @R1 @P0
  Scenario: menetapkan prospek kepada staf aktif
    Given staf penjualan memiliki izin dan prasyarat yang valid
    When staf penjualan menetapkan prospek kepada staf aktif
    Then penugasan dan riwayat perubahan tercatat

  @BDD-INB-006 @UF-INB-002 @negative @boundary @recovery @R1 @P0
  Scenario: staf tidak aktif atau tidak berwenang
    Given staf penjualan mencoba menetapkan prospek kepada staf aktif
    And staf tidak aktif atau tidak berwenang
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
