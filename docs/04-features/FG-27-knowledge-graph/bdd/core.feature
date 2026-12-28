@FG-27
Feature: menautkan produk ke sumber pengetahuan

  @BDD-KGR-001 @UF-KGR-001 @positive @e2e @R1 @P0
  Scenario: menautkan produk ke sumber pengetahuan
    Given editor memiliki izin dan prasyarat yang valid
    When editor menautkan produk ke sumber pengetahuan
    Then relasi menyertakan bukti yang dapat dibuka

  @BDD-KGR-002 @UF-KGR-001 @negative @boundary @R1 @P0
  Scenario: simpul tujuan sudah diarsipkan
    Given editor mencoba menautkan produk ke sumber pengetahuan
    And simpul tujuan sudah diarsipkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-KGR-003 @UF-KGR-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given editor tidak berwenang untuk objek atau tenant yang diminta
    When editor menautkan produk ke sumber pengetahuan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-KGR-004 @UF-KGR-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menautkan produk ke sumber pengetahuan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-KGR-005 @UF-KGR-002 @positive @R1 @P0
  Scenario: memastikan entitas produk yang ambigu
    Given editor memiliki izin dan prasyarat yang valid
    When editor memastikan entitas produk yang ambigu
    Then tautan graph dibuat setelah identitas dan bukti dipastikan

  @BDD-KGR-006 @UF-KGR-002 @negative @boundary @recovery @R1 @P0
  Scenario: entitas kandidat tidak dapat dibedakan
    Given editor mencoba memastikan entitas produk yang ambigu
    And entitas kandidat tidak dapat dibedakan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
