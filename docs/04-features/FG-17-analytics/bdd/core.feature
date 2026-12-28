@FG-17
Feature: menghitung omzet pesanan terpenuhi per hari

  @BDD-ANA-001 @UF-ANA-001 @positive @e2e @R1 @P0
  Scenario: menghitung omzet pesanan terpenuhi per hari
    Given analis memiliki izin dan prasyarat yang valid
    When analis menghitung omzet pesanan terpenuhi per hari
    Then hasil mengecualikan pesanan batal

  @BDD-ANA-002 @UF-ANA-001 @negative @boundary @R1 @P0
  Scenario: zona waktu usaha belum ditetapkan
    Given analis mencoba menghitung omzet pesanan terpenuhi per hari
    And zona waktu usaha belum ditetapkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-ANA-003 @UF-ANA-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given analis tidak berwenang untuk objek atau tenant yang diminta
    When analis menghitung omzet pesanan terpenuhi per hari
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-ANA-004 @UF-ANA-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menghitung omzet pesanan terpenuhi per hari diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-ANA-005 @UF-ANA-002 @positive @R1 @P0
  Scenario: membandingkan periode yang setara
    Given analis memiliki izin dan prasyarat yang valid
    When analis membandingkan periode yang setara
    Then perbandingan mencantumkan periode, zona waktu, sumber, dan perubahan nilai

  @BDD-ANA-006 @UF-ANA-002 @negative @boundary @recovery @R1 @P0
  Scenario: periode atau definisi KPI tidak dapat dibandingkan
    Given analis mencoba membandingkan periode yang setara
    And periode atau definisi KPI tidak dapat dibandingkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
