@FG-19
Feature: menguji kenaikan harga sepuluh persen

  @BDD-SIM-001 @UF-SIM-001 @positive @e2e @R1 @P0
  Scenario: menguji kenaikan harga sepuluh persen
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik menguji kenaikan harga sepuluh persen
    Then selisih margin tampil tanpa mengubah harga aktif

  @BDD-SIM-002 @UF-SIM-001 @negative @boundary @R1 @P0
  Scenario: biaya dasar tidak diketahui
    Given pemilik mencoba menguji kenaikan harga sepuluh persen
    And biaya dasar tidak diketahui
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SIM-003 @UF-SIM-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pemilik tidak berwenang untuk objek atau tenant yang diminta
    When pemilik menguji kenaikan harga sepuluh persen
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SIM-004 @UF-SIM-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi menguji kenaikan harga sepuluh persen diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SIM-005 @UF-SIM-002 @positive @R1 @P0
  Scenario: membandingkan beberapa skenario harga
    Given pemilik memiliki izin dan prasyarat yang valid
    When pemilik membandingkan beberapa skenario harga
    Then proyeksi dan asumsi tampil berdampingan tanpa mengubah data operasional

  @BDD-SIM-006 @UF-SIM-002 @negative @boundary @recovery @R1 @P0
  Scenario: asumsi tidak lengkap atau baseline kedaluwarsa
    Given pemilik mencoba membandingkan beberapa skenario harga
    And asumsi tidak lengkap atau baseline kedaluwarsa
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
