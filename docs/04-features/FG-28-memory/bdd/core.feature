@FG-28
Feature: mengonfirmasi preferensi dengan bukti

  @BDD-MEM-001 @UF-MEM-001 @positive @e2e @R1 @P0
  Scenario: mengonfirmasi preferensi dengan bukti
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mengonfirmasi preferensi dengan bukti
    Then memori dapat ditinjau dan dicabut

  @BDD-MEM-002 @UF-MEM-001 @negative @boundary @R1 @P0
  Scenario: bukti tidak lagi tersedia
    Given pemilik mencoba mengonfirmasi preferensi dengan bukti
    And bukti tidak lagi tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-MEM-003 @UF-MEM-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik mengonfirmasi preferensi dengan bukti
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-MEM-004 @UF-MEM-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengonfirmasi preferensi dengan bukti diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-MEM-005 @UF-MEM-002 @positive @R1 @P0
  Scenario: mencabut memori preferensi yang telah dikonfirmasi
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik mencabut memori preferensi yang telah dikonfirmasi
    Then memori tidak dipakai pada konteks baru dan koreksi tercatat

  @BDD-MEM-006 @UF-MEM-002 @negative @boundary @recovery @R1 @P0
  Scenario: aktor tidak memiliki izin atau versi memori berubah
    Given pemilik mencoba mencabut memori preferensi yang telah dikonfirmasi
    And aktor tidak memiliki izin atau versi memori berubah
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
