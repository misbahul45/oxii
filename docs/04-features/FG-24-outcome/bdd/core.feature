@FG-24
Feature: membandingkan hasil tindakan dengan target

  @BDD-OUT-001 @UF-OUT-001 @positive @e2e @R1 @P0
  Scenario: membandingkan hasil tindakan dengan target
    Given analis memiliki izin dan prasyarat yang valid
    When analis membandingkan hasil tindakan dengan target
    Then evaluasi mencatat selisih dan jendela pengukuran

  @BDD-OUT-002 @UF-OUT-001 @negative @boundary @R1 @P0
  Scenario: jendela pengukuran belum selesai
    Given analis mencoba membandingkan hasil tindakan dengan target
    And jendela pengukuran belum selesai
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-OUT-003 @UF-OUT-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given analis tidak berwenang untuk objek atau tenant yang diminta
    When analis membandingkan hasil tindakan dengan target
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-OUT-004 @UF-OUT-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi membandingkan hasil tindakan dengan target diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-OUT-005 @UF-OUT-002 @positive @R1 @P0
  Scenario: mencatat umpan balik atas hasil terukur
    Given analis memiliki izin dan prasyarat yang valid
    When analis mencatat umpan balik atas hasil terukur
    Then umpan balik terhubung ke jendela ukur, hasil, dan tindakan asal

  @BDD-OUT-006 @UF-OUT-002 @negative @boundary @recovery @R1 @P0
  Scenario: jendela ukur masih terbuka atau hasil belum diverifikasi
    Given analis mencoba mencatat umpan balik atas hasil terukur
    And jendela ukur masih terbuka atau hasil belum diverifikasi
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
