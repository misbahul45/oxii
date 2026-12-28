@FG-39
Feature: meninjau permintaan akses dukungan terbatas

  @BDD-ADM-001 @UF-ADM-001 @positive @e2e @R1 @P0
  Scenario: meninjau permintaan akses dukungan terbatas
    Given administrator memiliki izin dan prasyarat yang valid
    When administrator meninjau permintaan akses dukungan terbatas
    Then jejak audit memuat alasan dan masa berlaku akses

  @BDD-ADM-002 @UF-ADM-001 @negative @boundary @R1 @P0
  Scenario: persetujuan pemilik tidak ada
    Given administrator mencoba meninjau permintaan akses dukungan terbatas
    And persetujuan pemilik tidak ada
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-ADM-003 @UF-ADM-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given administrator tidak berwenang untuk objek atau tenant yang diminta
    When administrator meninjau permintaan akses dukungan terbatas
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-ADM-004 @UF-ADM-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi meninjau permintaan akses dukungan terbatas diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-ADM-005 @UF-ADM-002 @positive @R1 @P0
  Scenario: mencabut akses dukungan sementara
    Given administrator memiliki izin dan prasyarat yang valid
    When administrator mencabut akses dukungan sementara
    Then akses berakhir dan setiap penggunaan dapat diaudit

  @BDD-ADM-006 @UF-ADM-002 @negative @boundary @recovery @R1 @P0
  Scenario: grant tidak cocok dengan permintaan atau sesi operator masih aktif
    Given administrator mencoba mencabut akses dukungan sementara
    And grant tidak cocok dengan permintaan atau sesi operator masih aktif
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
