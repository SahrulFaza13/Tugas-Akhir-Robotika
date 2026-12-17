# Laporan Riset Modul 3: IMCLAB Blynk Mobile Arduino

**Topik:** Kendali PWM motor DC melalui aplikasi Blynk dan koneksi Wi-Fi ESP32.  
**Sumber pengamatan:** Program ESP32 dan dokumentasi eksperimen bertanggal 17 Oktober 2026.

## 1. Ringkasan Riset

Eksperimen ini menerapkan kendali perangkat iMCLab melalui aplikasi Blynk pada telepon seluler. ESP32 menerima nilai kendali melalui virtual pin, mengatur PWM penggerak motor, dan mengirim kembali nilai keluaran untuk ditampilkan pada aplikasi.

Dokumentasi Serial Monitor memperlihatkan koneksi ke Blynk Cloud, perubahan nilai PWM, serta perubahan status LED ON/OFF. Tampilan aplikasi menunjukkan nilai 185 pada indikator berskala 0–255. Hasil ini mendukung fungsi komunikasi aplikasi–cloud–ESP32 dan pembaruan nilai kendali. Nilai tersebut merupakan PWM menurut firmware, sedangkan RPM dan performa mekanis motor belum diukur.

## 2. Tujuan dan Pertanyaan Riset

Tujuan eksperimen adalah menghubungkan antarmuka seluler dengan pengendalian keluaran ESP32, menyediakan pelaporan status, dan menerapkan penghentian keluaran ketika perangkat mendeteksi kehilangan koneksi.

Pertanyaan riset yang dikaji adalah:

1. Apakah dokumentasi menunjukkan keberhasilan koneksi ESP32 ke Blynk?
2. Bagaimana nilai kendali dari aplikasi diterjemahkan menjadi keluaran PWM?
3. Bagaimana status pada aplikasi dibandingkan dengan log perangkat?

## 3. Dasar Kerja Sistem

```text
Aplikasi Blynk pada telepon seluler
              | nilai widget / virtual pin
              v
         Blynk Cloud
              | jaringan Wi-Fi dan internet
              v
            ESP32 ------> PWM penggerak motor dan LED
              |
              `---------> pelaporan nilai PWM / indikator ke Blynk
```

Pengaturan PWM menggunakan frekuensi 30 kHz dan resolusi 8 bit. Nilai kendali dibatasi pada rentang 0–255. Persentase duty cycle dibahas menggunakan `nilai / 255 × 100%`; besaran ini tidak menggantikan pengukuran kecepatan motor.

## 4. Alat, Konfigurasi, dan Pemetaan Virtual Pin

| Komponen / parameter | Konfigurasi |
| --- | --- |
| Perangkat | ESP32 pada kit iMCLab, penggerak dan motor DC |
| Pengembangan | Arduino IDE; dokumentasi menampilkan versi 2.3.3 dan board DOIT ESP32 DEVKIT V1 |
| Pustaka pada program | `Arduino.h`, `WiFi.h`, `BlynkSimpleEsp32.h` |
| Antarmuka pengguna | Aplikasi Blynk pada telepon seluler |
| LED / arah motor / PWM | GPIO 2 / GPIO 27 dan 26 / GPIO 12 |
| Serial Monitor | 115.200 baud |
| PWM | 30 kHz, 8 bit, rentang 0–255 |
| Nilai ON bawaan / langkah | 200 / 10 satuan PWM |
| Percobaan koneksi ulang pada kode | Wi-Fi setiap 10 detik; Blynk setiap 5 detik saat terputus |

Pemetaan berikut berasal dari callback dan fungsi publikasi pada [kode program](blynk_arduino/blynk_arduino.ino). Konfigurasi lengkap setiap widget di aplikasi tidak ditampilkan dalam dokumentasi.

| Virtual pin | Peran dalam program |
| --- | --- |
| `V0` | Menerima nilai PWM; juga menerima publikasi nilai PWM dari board |
| `V1` | Kendali ON/OFF; juga menerima publikasi status aktif |
| `V2` | Menambah PWM sebesar 10 ketika menerima nilai 1 |
| `V3` | Mengurangi PWM sebesar 10 ketika menerima nilai 1 |
| `V4` | STOP ketika menerima nilai 1 |
| `V5` | Publikasi nilai PWM untuk tampilan pemantauan |
| `V6` | Publikasi indikator aktif: 255 saat PWM > 0, selain itu 0 |

**Catatan reproduksi:** Pada berkas yang tersimpan, `BLYNK_TEMPLATE_ID`, `BLYNK_TEMPLATE_NAME`, dan `BLYNK_AUTH_TOKEN` masih kosong, sedangkan konfigurasi Wi-Fi berupa isian contoh. Nilai konfigurasi perangkat dan jaringan perlu diisi sebelum percobaan diulang. Dokumentasi koneksi berhasil berasal dari sesi pengujian yang telah memiliki konfigurasi tersebut.

## 5. Metode Eksperimen

Prosedur berikut merangkum alur penggunaan berdasarkan program dan bukti dokumentasi.

1. Menyiapkan template, perangkat, dan datastream Blynk sesuai pemetaan virtual pin.
2. Mengisi konfigurasi Blynk serta Wi-Fi pada program, kemudian mengunggahnya ke ESP32.
3. Memantau proses koneksi melalui Serial Monitor pada 115.200 baud.
4. Membuka dashboard perangkat pada aplikasi Blynk.
5. Mengubah nilai kendali dan menggunakan kontrol ON/OFF, lalu mengamati log PWM serta indikator.
6. Membandingkan nilai pada aplikasi dengan nilai yang dilaporkan perangkat.

Pengujian kehilangan koneksi dan pengukuran RPM tidak terlihat dalam dokumentasi hasil. Keduanya dibahas sebagai kemampuan kode dan kebutuhan evaluasi lanjutan.

## 6. Hasil, Dokumentasi, dan Analisis Gambar

### 6.1 Koneksi Blynk dan perubahan keluaran

![Serial Monitor menunjukkan koneksi Blynk berhasil dan perubahan PWM serta LED](../dokumentasi/experiment%203/Screenshot%202026-10-17%20155128.png)

*Gambar 1. Log koneksi dan perubahan keluaran pada Serial Monitor. Sumber: dokumentasi/experiment 3.*

**Analisis gambar:** Log menampilkan `Connecting to blynk.cloud:80`, diikuti `Ready (ping: 36ms)`. Setelah tersambung, program melaporkan PWM nol dan pesan bahwa motor dihentikan serta pengguna perlu memilih nilai dari aplikasi. Baris berikutnya menunjukkan beberapa perubahan PWM dan status LED. Hal ini mendukung keberhasilan sesi koneksi dan pemrosesan perubahan nilai kendali pada perangkat.

Beberapa data yang terbaca pada gambar adalah:

| Waktu pada Serial Monitor | Keluaran yang terlihat | Interpretasi |
| --- | --- | --- |
| 15:50:18.218 | `Ready (ping: 36ms)` | Sesi Blynk siap menurut log pustaka |
| 15:50:18.250 | `PWM=0/255 LED=OFF` | Keluaran awal nol setelah koneksi |
| 15:50:27.238 | `PWM=92/255 LED=ON` | Perubahan nilai keluaran menjadi nonnol |
| 15:50:32.048 | `PWM=245/255 LED=ON` | Nilai PWM tinggi pada sesi ini |
| 15:50:38.094 | `PWM=0/255 LED=OFF` | Keluaran kembali nol |
| 15:50:55.463 | `PWM=185/255 LED=ON` | Nilai terakhir yang terlihat pada gambar |

Nilai `ping: 36ms` merupakan informasi dari log koneksi Blynk. Nilai tersebut tidak digunakan sebagai pengukuran latensi dari penekanan widget sampai respons mekanis motor.

### 6.2 Tampilan dashboard seluler

<img src="../dokumentasi/experiment%203/WhatsApp%20Image%202026-10-17%20at%2015.52.54.jpeg" alt="Dashboard Blynk imclab test dengan indikator 185 pada skala 0 sampai 255, slider, dan tombol bertuliskan OFF" width="360">

*Gambar 2. Dashboard Blynk pada telepon seluler. Sumber: dokumentasi/experiment 3.*

**Analisis gambar:** Dashboard menampilkan nama perangkat `imclab test`, indikator bernilai 185, slider, dan tombol bertuliskan `OFF`. Angka 185 berada pada skala 0–255, sesuai rentang PWM pada program. Nilai ini setara dengan sekitar 72,5% dari skala PWM dan sama dengan nilai terakhir yang terlihat pada Gambar 1.

Kesamaan angka tersebut mendukung konsistensi nilai antara dokumentasi aplikasi dan log, tetapi kedua gambar bukan rekaman yang tersinkronisasi. Teks `OFF` pada tombol juga tidak cukup untuk menetapkan kondisi motor saat itu: pengaturan label, mode widget, dan pemetaan widget aktual tidak terlihat. Pembahasan status keluaran karena itu mengacu pada log firmware dan pemetaan kode, tanpa mengasumsikan arti label tombol.

### 6.3 Perangkat pengujian

<img src="../dokumentasi/experiment%203/WhatsApp%20Image%202026-10-17%20at%2015.53.13.jpeg" alt="Laptop terhubung melalui kabel USB ke kit iMCLab dengan ESP32 dan motor DC" width="360">

*Gambar 3. Susunan laptop dan perangkat iMCLab selama eksperimen Blynk. Sumber: dokumentasi/experiment 3.*

**Analisis gambar:** Foto menunjukkan laptop, kabel USB, ESP32, dan motor DC pada kit. Kabel USB tetap digunakan pada susunan ini, antara lain untuk komunikasi serial dan/atau suplai board. Kendali melalui Blynk pada tingkat perangkat lunak didukung oleh Gambar 1–2. Foto ini sendiri belum menunjukkan pengoperasian perangkat tanpa kabel USB ataupun mengukur putaran motor.

## 7. Pembahasan

### 7.1 Perubahan dari kendali lokal ke kendali jaringan

Pada modul dasar dan Python, perintah utama dikirim melalui USB serial. Pada modul ini, callback `BLYNK_WRITE` menerima nilai dari layanan Blynk. Fungsi `applyMotor()` membatasi nilai ke rentang 0–255 dan mengatur keluaran PWM serta indikator LED. Dokumentasi menunjukkan bahwa koneksi jaringan telah tercapai dan beberapa nilai keluaran telah diproses selama satu sesi.

### 7.2 Kondisi awal dan kehilangan koneksi

Callback `BLYNK_CONNECTED()` menerapkan PWM nol dan memublikasikan keadaan tersebut. Program tidak meminta pemulihan otomatis nilai kendali lama dari server. Dengan demikian, menurut rancangan kode, perangkat menunggu perintah baru setelah koneksi terbentuk kembali.

Fungsi `stopOnDisconnect()` juga menetapkan PWM nol ketika program mendeteksi Wi-Fi atau Blynk terputus. Bukti pengujian pemutusan koneksi belum tersedia, sehingga waktu deteksi dan waktu berhenti motor belum dapat dinyatakan. Mekanisme ini bergantung pada koneksi yang telah terdeteksi putus; kode tidak menetapkan durasi maksimum untuk setiap perintah PWM aktif.

### 7.3 Pelaporan status dan arti nilai PWM

Program memublikasikan perubahan status dengan jarak antarpublikasi sekurang-kurangnya satu detik pada alur normal `loop()`. Pelaporan ini membantu aplikasi menampilkan keadaan menurut firmware, tetapi bukan umpan balik sensor motor. LED ON berarti nilai keluaran yang diminta lebih besar dari nol. Tidak ada bukti pengukuran arus, torsi, atau RPM pada eksperimen ini.

## 8. Keterbatasan dan Pengembangan

- Hasil berasal dari satu rangkaian dokumentasi; jumlah pengulangan dan tingkat keberhasilan koneksi belum dihitung.
- Konfigurasi datastream serta widget belum direkam secara lengkap.
- Perubahan PWM terlihat dalam log, tetapi hubungan waktu antara setiap interaksi aplikasi dan keluaran perangkat belum diukur.
- Perilaku ketika jaringan terputus atau tersambung kembali tersedia pada kode dan belum dibuktikan melalui dokumentasi pengujian khusus.
- Pengembangan dapat mencakup pencatatan waktu perintah, pengujian putus koneksi, dan sensor RPM untuk membandingkan nilai kendali dengan respons mekanis.

## 9. Kesimpulan

Dokumentasi menunjukkan ESP32 berhasil tersambung ke Blynk dan memproses perubahan PWM serta status LED. Dashboard seluler menampilkan nilai 185 yang konsisten dengan nilai terakhir pada log perangkat. Eksperimen mendukung penerapan kendali PWM melalui jaringan, sementara performa mekanis, latensi kendali, dan penghentian saat koneksi terputus masih memerlukan pengujian terukur.

## 10. Sumber Data

- [Kode program blynk_arduino.ino](blynk_arduino/blynk_arduino.ino), sumber konfigurasi, callback, dan mekanisme pelaporan.
- [Folder dokumentasi eksperimen 3](../dokumentasi/experiment%203/), sumber Gambar 1–3.

Laporan disusun berdasarkan kode dan dokumentasi tersimpan, tanpa menghubungkan ulang perangkat atau layanan Blynk saat penulisan.
