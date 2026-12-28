@FG-07
Feature: menentukan target margin dan tenggat

  @BDD-STR-001 @UF-STR-001 @positive @e2e @R1 @P0
  Scenario: menentukan target margin dan tenggat
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menentukan target margin dan tenggat
    Then rencana mencatat selisih dari margin awal

  @BDD-STR-002 @UF-STR-001 @negative @boundary @R1 @P0
  Scenario: tenggat sudah lewat
    Given pemilik mencoba menentukan target margin dan tenggat
    And tenggat sudah lewat
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-STR-003 @UF-STR-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik menentukan target margin dan tenggat
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-STR-004 @UF-STR-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menentukan target margin dan tenggat diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-STR-005 @UF-STR-002 @positive @R1 @P0
  Scenario: meninjau kemajuan strategi terhadap KPI
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik meninjau kemajuan strategi terhadap KPI
    Then kemajuan dihitung dari baseline, target, dan periode yang disepakati

  @BDD-STR-006 @UF-STR-002 @negative @boundary @recovery @R1 @P0
  Scenario: baseline atau periode ukur tidak tersedia
    Given pemilik mencoba meninjau kemajuan strategi terhadap KPI
    And baseline atau periode ukur tidak tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
