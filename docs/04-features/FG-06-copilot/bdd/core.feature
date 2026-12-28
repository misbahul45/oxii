@FG-06
Feature: menanyakan kebijakan retur

  @BDD-COP-001 @UF-COP-001 @positive @e2e @R1 @P0
  Scenario: menanyakan kebijakan retur
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menanyakan kebijakan retur
    Then jawaban mencantumkan kutipan dokumen aktif

  @BDD-COP-002 @UF-COP-001 @negative @boundary @R1 @P0
  Scenario: dokumen rujukan sudah dicabut
    Given pemilik mencoba menanyakan kebijakan retur
    And dokumen rujukan sudah dicabut
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-COP-003 @UF-COP-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik menanyakan kebijakan retur
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-COP-004 @UF-COP-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menanyakan kebijakan retur diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-COP-005 @UF-COP-002 @positive @R1 @P0
  Scenario: menjawab pertanyaan usaha dengan bukti
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menjawab pertanyaan usaha dengan bukti
    Then jawaban menyertakan rujukan sumber berwenang dan batas kepastian

  @BDD-COP-006 @UF-COP-002 @negative @boundary @recovery @R1 @P0
  Scenario: sumber tidak tersedia atau bertentangan
    Given pemilik mencoba menjawab pertanyaan usaha dengan bukti
    And sumber tidak tersedia atau bertentangan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
