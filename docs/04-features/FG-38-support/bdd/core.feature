@FG-38
Feature: membuka tiket dengan kode insiden

  @BDD-SUP-001 @UF-SUP-001 @positive @e2e @R1 @P0
  Scenario: membuka tiket dengan kode insiden
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota membuka tiket dengan kode insiden
    Then tiket memiliki nomor pelacakan tanpa akses otomatis ke data

  @BDD-SUP-002 @UF-SUP-001 @negative @boundary @R1 @P0
  Scenario: lampiran mengandung rahasia
    Given anggota mencoba membuka tiket dengan kode insiden
    And lampiran mengandung rahasia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SUP-003 @UF-SUP-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given anggota tidak berwenang untuk objek atau tenant yang diminta
    When anggota membuka tiket dengan kode insiden
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SUP-004 @UF-SUP-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi membuka tiket dengan kode insiden diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SUP-005 @UF-SUP-002 @positive @R1 @P0
  Scenario: menyunting rahasia dari tiket dukungan
    Given anggota memiliki izin dan prasyarat yang valid
    When anggota menyunting rahasia dari tiket dukungan
    Then tiket menyimpan ringkasan tersunting tanpa kredensial atau token

  @BDD-SUP-006 @UF-SUP-002 @negative @boundary @recovery @R1 @P0
  Scenario: rahasia masih ada di lampiran atau isi tiket
    Given anggota mencoba menyunting rahasia dari tiket dukungan
    And rahasia masih ada di lampiran atau isi tiket
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
