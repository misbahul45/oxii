@FG-10
Feature: mengonfirmasi dua unit produk dalam pesanan

  @BDD-SAL-001 @UF-SAL-001 @positive @e2e @R1 @P0
  Scenario: mengonfirmasi dua unit produk dalam pesanan
    Given kasir memiliki izin dan draft pesanan berisi dua unit produk yang valid
    When kasir mengonfirmasi dua unit produk dalam pesanan
    Then pesanan menyimpan harga saat konfirmasi dan reservasi dua unit

  @BDD-SAL-002 @UF-SAL-001 @negative @boundary @R1 @P0
  Scenario: kuantitas diminta melebihi stok tersedia
    Given kasir mencoba mengonfirmasi dua unit produk dalam pesanan
    And kuantitas diminta melebihi stok tersedia
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SAL-003 @UF-SAL-001 @authorization @tenant @R1 @P0
  Scenario: akses tidak berwenang
    Given kasir tidak berwenang untuk objek atau tenant yang diminta
    When kasir mengonfirmasi dua unit produk dalam pesanan
    Then sistem menolak operasi tanpa efek samping atau kebocoran data

  @BDD-SAL-004 @UF-SAL-001 @recovery @idempotency @R1 @P0
  Scenario: retry dengan Idempotency-Key yang sama
    Given operasi mengonfirmasi dua unit produk dalam pesanan diproses dengan `Idempotency-Key` tertentu
    When klien mencoba ulang dengan key sama dan request ID percobaan baru
    Then hasil sebelumnya dikembalikan tanpa efek kedua

  @BDD-SAL-005 @UF-SAL-001 @concurrency @idempotency @R1 @P0
  Scenario: dua permintaan bersamaan
    Given dua aktor mengubah versi atau sumber yang sama
    When kedua permintaan diproses bersamaan
    Then hanya satu pesanan menerima reservasi stok dan pesanan lain berstatus konflik

  @BDD-SAL-006 @UF-SAL-002 @positive @R1 @P0
  Scenario: membatalkan pesanan sebelum pemenuhan
    Given kasir memiliki izin dan prasyarat yang valid
    When kasir membatalkan pesanan sebelum pemenuhan
    Then pesanan dibatalkan dan reservasi stok dilepas satu kali

  @BDD-SAL-007 @UF-SAL-002 @negative @boundary @recovery @R1 @P0
  Scenario: pesanan sudah dipenuhi atau dibatalkan
    Given kasir mencoba membatalkan pesanan sebelum pemenuhan
    And pesanan sudah dipenuhi atau dibatalkan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SAL-008 @UF-SAL-003 @positive @R1 @P0
  Scenario: mencatat pembayaran pesanan
    Given kasir memiliki izin dan prasyarat yang valid
    When kasir mencatat pembayaran pesanan
    Then pembayaran, mata uang, waktu, dan status terhubung ke pesanan yang benar

  @BDD-SAL-009 @UF-SAL-003 @negative @boundary @recovery @R1 @P0
  Scenario: jumlah atau mata uang tidak cocok dengan saldo pesanan
    Given kasir mencoba mencatat pembayaran pesanan
    And jumlah atau mata uang tidak cocok dengan saldo pesanan
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SAL-010 @UF-SAL-004 @positive @R1 @P0
  Scenario: mencatat retur dan pengembalian dana
    Given kasir memiliki izin dan prasyarat yang valid
    When kasir mencatat retur dan pengembalian dana
    Then retur merujuk barang yang dipenuhi dan refund tidak melebihi pembayaran tertangkap

  @BDD-SAL-011 @UF-SAL-004 @negative @boundary @recovery @R1 @P0
  Scenario: barang belum dipenuhi atau refund melebihi nilai yang dibayar
    Given kasir mencoba mencatat retur dan pengembalian dana
    And barang belum dipenuhi atau refund melebihi nilai yang dibayar
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti

  @BDD-SAL-012 @UF-SAL-005 @positive @R1 @P0
  Scenario: mencatat pemenuhan dan pengiriman pesanan
    Given kasir memiliki izin dan prasyarat yang valid
    When kasir mencatat pemenuhan dan pengiriman pesanan
    Then status pemenuhan dan bukti pengiriman terhubung ke pesanan dan tenant yang sama

  @BDD-SAL-013 @UF-SAL-005 @negative @boundary @recovery @R1 @P0
  Scenario: pesanan belum dibayar sesuai syarat atau sudah selesai
    Given kasir mencoba mencatat pemenuhan dan pengiriman pesanan
    And pesanan belum dibayar sesuai syarat atau sudah selesai
    When sistem memvalidasi operasi
    Then kondisi sebelumnya tetap utuh dan penolakan dapat ditindaklanjuti
