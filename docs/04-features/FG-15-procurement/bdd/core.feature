@FG-15
Feature: mencatat pesanan pembelian ke pemasok

  @BDD-PUR-001 @UF-PUR-001 @positive @e2e @R1 @P0
  Scenario: mencatat pesanan pembelian ke pemasok
    Given pembeli memiliki izin dan prasyarat yang valid
    When pembeli mencatat pesanan pembelian ke pemasok
    Then total mengikuti kuantitas dikali harga tanpa menambah stok

  @BDD-PUR-002 @UF-PUR-001 @negative @boundary @R1 @P0
  Scenario: kuantitas bernilai nol
    Given pembeli mencoba mencatat pesanan pembelian ke pemasok
    And kuantitas bernilai nol
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-PUR-003 @UF-PUR-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given pembeli tidak berwenang untuk objek atau tenant yang diminta
    When pembeli mencatat pesanan pembelian ke pemasok
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-PUR-004 @UF-PUR-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mencatat pesanan pembelian ke pemasok diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-PUR-005 @UF-PUR-002 @positive @R1 @P0
  Scenario: mencatat penerimaan barang sebagian
    Given pembeli memiliki izin dan prasyarat yang valid
    When pembeli mencatat penerimaan barang sebagian
    Then jumlah diterima dan sisa pesanan pembelian tercatat terpisah

  @BDD-PUR-006 @UF-PUR-002 @negative @boundary @recovery @R1 @P0
  Scenario: jumlah diterima melebihi jumlah pesanan
    Given pembeli mencoba mencatat penerimaan barang sebagian
    And jumlah diterima melebihi jumlah pesanan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
