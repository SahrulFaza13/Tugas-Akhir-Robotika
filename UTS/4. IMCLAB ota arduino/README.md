# Laporan Riset Modul 4: IMCLAB OTA Arduino

**Topik:** Pembaruan firmware ESP32 melalui Wi-Fi menggunakan ArduinoOTA dengan perubahan LED sebagai indikator fungsional.  
**Sumber pengamatan:** Program ESP32 dan dokumentasi eksperimen bertanggal 17 Oktober 2026.

## 1. Ringkasan Riset

Eksperimen ini mempelajari pembaruan firmware secara over-the-air (OTA) pada ESP32. Perangkat membentuk access point bernama `iMCLab-OTA`, sedangkan komputer terhubung ke jaringan tersebut untuk mengirim firmware melalui port jaringan Arduino IDE. Perubahan konstanta `LED_ON` digunakan untuk menghasilkan dua kondisi LED yang dapat dibandingkan secara visual.

Dokumentasi menunjukkan port `imclab-ota at 192.168.4.1`, proses kompilasi, serta keluaran unggahan `100% Done...`. Dua foto perangkat juga memperlihatkan kondisi LED biru yang berbeda, dengan konektor USB sisi komputer tampak tidak terpasang. Hasil ini mendukung keberhasilan unggahan melalui jaringan menurut Arduino IDE dan demonstrasi dua kondisi indikator. Durasi unggahan, pengulangan, dan keterkaitan versi firmware dengan setiap foto belum dicatat sebagai rangkaian pengukuran lengkap.

## 2. Tujuan dan Pertanyaan Riset

Tujuan eksperimen adalah menyediakan jalur pembaruan firmware melalui jaringan lokal yang dibentuk ESP32 dan mengamati perubahan perilaku sederhana setelah firmware diperbarui.

Pertanyaan riset yang dikaji adalah:

1. Apakah ESP32 terdeteksi sebagai target unggahan jaringan pada Arduino IDE?
2. Apakah proses unggahan pada dokumentasi mencapai tahap selesai?
3. Bagaimana perubahan `LED_ON` digunakan untuk memeriksa perilaku firmware?

## 3. Dasar Kerja dan Rancangan Sistem

```text
Komputer dengan Arduino IDE
          | terhubung ke Wi-Fi iMCLab-OTA
          | mengunggah firmware melalui jaringan
          v
ESP32: access point 192.168.4.1
          | ArduinoOTA.begin() dan ArduinoOTA.handle()
          | menjalankan firmware setelah pembaruan
          `-- GPIO 2 --> LED sesuai konstanta LED_ON

GPIO 12, 27, dan 26 diatur LOW pada setup untuk menonaktifkan penggerak motor.
```

Berbeda dari mode station yang bergabung ke router, kode modul ini menggunakan `WIFI_AP` dan membentuk jaringan sendiri. Alur eksperimen tidak menggunakan Blynk Cloud. Program memanggil `ArduinoOTA.begin()` setelah access point berhasil dibuat, lalu melayani proses OTA melalui `ArduinoOTA.handle()` pada `loop()`.

## 4. Alat, Perangkat Lunak, dan Konfigurasi

| Komponen / parameter | Konfigurasi |
| --- | --- |
| Perangkat | ESP32 pada kit iMCLab dan LED indikator |
| Perangkat pengembangan | Laptop dengan Wi-Fi dan Arduino IDE |
| IDE / board pada dokumentasi | Arduino IDE 2.3.3 / DOIT ESP32 DEVKIT V1 |
| Pustaka pada program | `Arduino.h`, `WiFi.h`, `ArduinoOTA.h` |
| Mode jaringan | Access point (`WIFI_AP`) |
| Nama jaringan | `iMCLab-OTA` |
| Hostname OTA | `imclab-ota` |
| IP / subnet mask pada kode | `192.168.4.1` / `255.255.255.0` |
| Port layanan OTA pada kode | 3232 |
| LED | GPIO 2 |
| Penggerak motor saat setup | Enable GPIO 12 dan input GPIO 27/26 diatur LOW |
| Serial | 115.200 baud untuk pesan diagnostik |
| Variabel pembeda firmware | `LED_ON = false` atau `LED_ON = true` |

Kode menetapkan kata sandi access point dan kata sandi OTA secara terpisah. Keduanya digunakan sesuai konfigurasi pada [program ota_arduino](ota_arduino/ota_arduino.ino).

## 5. Metode Eksperimen

Prosedur berikut disusun berdasarkan program dan urutan dokumentasi yang tersedia.

1. Mengunggah firmware yang menyediakan layanan OTA melalui USB sebagai persiapan awal.
2. Menyalakan perangkat dan menghubungkan Wi-Fi laptop ke access point `iMCLab-OTA`.
3. Memilih target jaringan `imclab-ota at 192.168.4.1` pada menu port Arduino IDE.
4. Menyiapkan varian firmware dengan konstanta `LED_ON` yang berbeda. Kode tersimpan saat penyusunan laporan bernilai `false`, sedangkan tangkapan layar proses unggahan menunjukkan `true`.
5. Mengompilasi dan mengunggah firmware melalui port jaringan, menggunakan autentikasi OTA sesuai konfigurasi.
6. Memeriksa keluaran proses unggahan dan membandingkan kondisi LED pada perangkat.

Prosedur ini menjelaskan cara reproduksi berdasarkan artefak. Tidak tersedia transkrip lengkap setiap langkah atau identitas biner untuk memasangkan masing-masing foto dengan satu unggahan tertentu.

## 6. Hasil, Dokumentasi, dan Analisis Gambar

### 6.1 ESP32 terdeteksi sebagai target jaringan

![Menu port Arduino IDE menampilkan imclab-ota pada alamat 192.168.4.1](../dokumentasi/experiment%204/Screenshot%202026-10-17%20161253.png)

*Gambar 1. Pemilihan port jaringan ESP32 pada Arduino IDE. Sumber: dokumentasi/experiment 4.*

**Analisis gambar:** Menu **Tools → Port** menampilkan `imclab-ota at 192.168.4.1` dalam kelompok **Network ports** dan target tersebut terpilih. Ini mendukung keterdeteksian perangkat sebagai tujuan unggahan jaringan. Keluaran konsol di bagian bawah masih memuat `Hard resetting via RTS pin...` dari proses serial sebelumnya; bagian tersebut tidak digunakan sebagai bukti bahwa unggahan OTA telah selesai.

### 6.2 Persiapan firmware LED ON dan kompilasi

![Arduino IDE mengompilasi sketch dengan LED_ON true dan target jaringan 192.168.4.1](../dokumentasi/experiment%204/Screenshot%202026-10-17%20161417.png)

*Gambar 2. Proses kompilasi firmware dengan `LED_ON = true`. Sumber: dokumentasi/experiment 4.*

**Analisis gambar:** Konstanta `LED_ON` terlihat bernilai `true`, target board menggunakan ikon jaringan, dan status IDE menunjukkan `Compiling sketch...`. Gambar ini membuktikan tahap persiapan kompilasi varian LED ON. Status kompilasi yang masih berlangsung belum cukup untuk menyatakan bahwa firmware telah terunggah atau dijalankan.

### 6.3 Unggahan mencapai tahap selesai

![Keluaran Arduino IDE menampilkan progres unggahan hingga 100 persen Done pada target jaringan](../dokumentasi/experiment%204/Screenshot%202026-10-17%20161443.png)

*Gambar 3. Keluaran unggahan firmware mencapai `100% Done...`. Sumber: dokumentasi/experiment 4.*

**Analisis gambar:** Konsol menampilkan progres unggahan yang berakhir pada `100% Done...`, sementara status target menunjuk board pada `192.168.4.1`. Ini merupakan bukti perangkat lunak bahwa proses unggahan jaringan mencapai tahap selesai menurut Arduino IDE. Gambar ini tidak menampilkan log boot atau identitas firmware setelah reboot, sehingga verifikasi perilaku perangkat dibahas secara terpisah melalui foto LED.

### 6.4 Perangkat dengan LED biru tidak tampak menyala

<img src="../dokumentasi/experiment%204/WhatsApp%20Image%202026-10-17%20at%2016.18.01.jpeg" alt="Kit iMCLab dengan indikator merah dan hijau menyala, LED biru tidak tampak menyala, dan konektor USB sisi komputer terlepas" width="360">

*Gambar 4. Kondisi perangkat dengan LED biru tidak tampak menyala. Sumber: dokumentasi/experiment 4.*

**Analisis gambar:** Indikator merah dan hijau terlihat menyala, sedangkan LED biru tidak tampak menyala. Konektor USB sisi komputer tampak terlepas dan kabel daya dengan konektor barrel terpasang pada kit. Susunan ini menunjukkan bahwa kondisi perangkat pada foto tidak memerlukan sambungan data USB ke laptop. Kondisi LED sesuai dengan varian `LED_ON = false`, tetapi foto tidak memuat penanda versi firmware.

### 6.5 Perangkat dengan LED biru menyala

<img src="../dokumentasi/experiment%204/WhatsApp%20Image%202026-10-17%20at%2016.18.01%20%281%29.jpeg" alt="Kit iMCLab di dekat laptop dengan LED biru menyala dan konektor USB sisi komputer tampak terlepas" width="720">

*Gambar 5. Kondisi perangkat dengan LED biru tampak menyala. Sumber: dokumentasi/experiment 4.*

**Analisis gambar:** LED biru pada ESP32 tampak menyala dan konektor USB sisi komputer masih terlihat terlepas. Dibandingkan Gambar 4, terdapat perbedaan keluaran indikator yang sesuai dengan tujuan membedakan firmware LED OFF dan LED ON. Nama berkas kedua foto mencatat waktu yang sama sampai tingkat detik, sehingga urutan pengambilan foto tidak disimpulkan hanya dari akhiran `(1)`.

## 7. Pembahasan

### 7.1 Tingkat bukti keberhasilan OTA

| Tahap | Bukti yang tersedia | Kesimpulan yang didukung |
| --- | --- | --- |
| Penemuan target | Port `imclab-ota at 192.168.4.1` pada Gambar 1 | Target jaringan terdeteksi dan terpilih |
| Persiapan firmware | `LED_ON = true` dan proses kompilasi pada Gambar 2 | Varian LED ON disiapkan untuk unggahan |
| Proses unggah | `100% Done...` pada Gambar 3 | Unggahan selesai menurut keluaran IDE |
| Pengamatan perangkat | Dua kondisi LED pada Gambar 4–5 | Perbedaan indikator terlihat pada perangkat |
| Identitas firmware sesudah reboot | Tidak tersedia log versi atau hash | Pasangan pasti antara biner dan setiap foto belum diverifikasi |

Rangkaian dokumentasi mendukung demonstrasi fungsional OTA. Namun, foto perangkat dan log unggahan tidak digunakan untuk menghitung tingkat keberhasilan berulang atau untuk menyatakan keandalan jangka panjang.

### 7.2 Perbedaan kendali langsung dan pembaruan firmware

Pada modul sebelumnya, perintah mengubah keluaran ketika program yang sama sedang berjalan. Dalam modul OTA, `LED_ON` merupakan konstanta program dan dibaca ketika `setup()` dijalankan. Mengubah nilai di editor saja belum mengubah LED pada perangkat; firmware perlu dikompilasi, diunggah, dan dijalankan kembali. Perubahan LED karena itu dipakai sebagai pemeriksaan perilaku firmware, bukan sebagai kendali jarak jauh melalui widget.

### 7.3 Layanan OTA dan penggerak motor

Program mengaktifkan layanan hanya setelah konfigurasi access point berhasil. Variabel `otaStarted` mengatur pemanggilan `ArduinoOTA.handle()` pada `loop()`, dengan jeda 2 ms. Callback yang terdaftar menyediakan pesan awal, progres, akhir, dan jenis kesalahan OTA. Pesan callback tersebut tersedia pada implementasi, tetapi tidak seluruhnya tampil dalam dokumentasi hasil.

Penggerak motor dinonaktifkan pada awal `setup()`, sehingga rancangan pengujian berfokus pada LED. Kondisi putaran motor tidak dijadikan indikator keberhasilan OTA. Keberhasilan penghentian keluaran motor juga belum diverifikasi melalui pengukuran tersendiri.

### 7.4 Perbedaan kode tersimpan dan tangkapan layar

Berkas `ota_arduino.ino` yang tersedia saat laporan disusun menetapkan `LED_ON = false`. Gambar 2–3 menampilkan `LED_ON = true`. Perbedaan ini sesuai dengan rancangan dua varian uji yang disebut pada komentar program. Akan tetapi, dokumentasi yang tersedia belum mencatat seluruh siklus unggahan OFF dan ON beserta log boot masing-masing. Laporan mempertahankan perbedaan tersebut sebagai informasi sumber, tanpa menganggap kode tersimpan identik dengan firmware pada semua foto.

## 8. Keterbatasan dan Pengembangan

- Durasi unggahan tidak dihitung dari jarak waktu nama berkas, karena batas awal dan akhir pengukuran tidak direkam.
- Jumlah percobaan, kegagalan unggahan, jangkauan jaringan, dan kestabilan koneksi belum dievaluasi secara kuantitatif.
- Foto LED belum dipasangkan dengan identitas firmware atau log boot yang sama.
- Pengembangan dapat dilakukan dengan menambahkan penanda versi, merekam unggahan dan reboot secara utuh, serta mengulang siklus OFF–ON–OFF dengan catatan waktu.

## 9. Kesimpulan

ESP32 terdokumentasi terdeteksi sebagai target jaringan pada `192.168.4.1`, dan proses unggahan firmware mencapai `100% Done...` pada Arduino IDE. Foto perangkat menunjukkan dua kondisi LED yang sesuai dengan rancangan varian firmware OFF dan ON. Eksperimen mendukung penggunaan OTA untuk demonstrasi pembaruan firmware melalui access point ESP32; waktu unggah, keandalan berulang, dan identitas firmware pada setiap foto masih memerlukan pencatatan tambahan.

## 10. Sumber Data

- [Kode program ota_arduino.ino](ota_arduino/ota_arduino.ino), sumber konfigurasi access point, layanan OTA, dan pengaturan LED.
- [Folder dokumentasi eksperimen 4](../dokumentasi/experiment%204/), sumber Gambar 1–5.

Laporan disusun dari kode dan dokumentasi yang tersedia, tanpa kompilasi, unggahan, atau pengujian ulang perangkat saat penulisan.
