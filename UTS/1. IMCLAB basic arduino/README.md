# Laporan Riset Modul 1: IMCLAB Basic Arduino

**Topik:** Kendali LED dan motor DC melalui komunikasi serial pada ESP32.  
**Sumber pengamatan:** Dokumentasi eksperimen bertanggal 17 Oktober 2026 dan kode program pada folder modul ini.

## 1. Ringkasan Riset

Eksperimen ini mempelajari hubungan antara perintah dari komputer, keluaran digital ESP32, dan pengaturan penggerak motor pada perangkat iMCLab. Program menerima karakter `1` dan `0` melalui komunikasi serial. Karakter `1` menyalakan LED sekaligus memberikan keluaran PWM ke penggerak motor, sedangkan karakter `0` memadamkan LED dan mengubah nilai PWM menjadi nol.

Dokumentasi memperlihatkan perangkat yang terhubung melalui USB serta dua kondisi indikator LED biru yang berbeda. Hasil tersebut mendukung pengamatan perubahan kondisi LED pada perangkat. Hubungan perintah dengan keluaran motor dijelaskan berdasarkan kode; foto diam yang tersedia belum cukup untuk membuktikan kecepatan atau kondisi putaran motor secara pasti.

## 2. Tujuan dan Pertanyaan Riset

Tujuan eksperimen adalah memahami penerimaan perintah serial, pengaturan pin digital, dan penggunaan PWM sebagai masukan penggerak motor DC.

Pertanyaan yang dikaji adalah: bagaimana program menerjemahkan perintah `1` dan `0` menjadi keadaan LED dan keluaran penggerak motor?

## 3. Dasar Kerja Sistem

Alur kendali pada modul ini adalah:

```text
Komputer / Serial Monitor
          | karakter 1 atau 0 melalui USB serial
          v
        ESP32
          |-- GPIO 2 ----------> LED indikator
          |-- GPIO 27 dan 26 --> arah penggerak motor
          `-- GPIO 12 ---------> PWM penggerak motor DC
```

Program menetapkan frekuensi PWM sebesar 30.000 Hz dengan resolusi 8 bit. Untuk membahas nilai perintah, persentase duty cycle dihitung sebagai `nilai PWM / 255 × 100%`. Persentase ini merupakan representasi nilai kendali dalam program, bukan hasil pengukuran kecepatan motor.

## 4. Alat, Bahan, dan Konfigurasi

| Komponen / parameter | Konfigurasi berdasarkan kode dan dokumentasi |
| --- | --- |
| Pengendali | ESP32 pada perangkat iMCLab |
| Aktuator | Motor DC dan rangkaian penggerak pada kit |
| Antarmuka komputer | Arduino IDE / Serial Monitor dan kabel USB |
| LED indikator | GPIO 2 |
| Masukan arah motor | GPIO 27 dan GPIO 26 |
| Enable / PWM motor | GPIO 12 |
| Komunikasi serial | 115.200 baud |
| PWM | 30 kHz, resolusi 8 bit |
| Nilai saat `MotorOn()` | 250 dari skala 0–255, sekitar 98,0% |
| Nilai saat `MotorOff()` | 0 |

Jenis IC penggerak, tegangan suplai, dan spesifikasi motor tidak dicatat secara terukur dalam bahan yang tersedia, sehingga tidak ditetapkan sebagai parameter hasil eksperimen.

## 5. Metode Eksperimen

Prosedur berikut disusun dari alur program dan konfigurasi perangkat yang didokumentasikan.

1. Menghubungkan ESP32 pada kit iMCLab ke komputer melalui USB.
2. Membuka [program basic_arduino](basic_arduino/basic_arduino.ino), memilih board dan port yang sesuai, lalu mengunggah program.
3. Membuka Serial Monitor dengan baud rate 115.200.
4. Mengirim karakter `1`, kemudian mengamati LED dan respons perangkat.
5. Mengirim karakter `0`, kemudian membandingkan kondisi LED dan respons perangkat.
6. Mendokumentasikan kondisi perangkat sebagai bahan analisis.

Variabel masukan adalah karakter serial. Keluaran yang dianalisis dari kode adalah kondisi LED dan nilai PWM, sedangkan bukti visual yang tersedia adalah kondisi indikator pada perangkat. Tidak tersedia catatan urutan pengiriman perintah maupun pengukuran RPM.

## 6. Hasil dan Dokumentasi

### 6.1 Kondisi LED biru menyala

<img src="../dokumentasi/experiment%201/WhatsApp%20Image%202026-10-17%20at%2014.15.12.jpeg" alt="Kit iMCLab dengan LED biru pada ESP32 menyala dan kabel USB terpasang" width="360">

*Gambar 1. Perangkat iMCLab dengan LED biru pada board ESP32 tampak menyala. Sumber: dokumentasi/experiment 1.*

**Analisis gambar:** ESP32 terpasang pada kit dan terhubung dengan kabel USB. LED biru terlihat menyala bersama indikator merah dan hijau pada rangkaian. Kondisi LED biru sesuai dengan keluaran yang diatur program ketika karakter `1` diterima. Karena perintah serial tidak ikut tertangkap dalam foto, keterkaitan langsung antara satu perintah tertentu dan foto ini belum terekam.

### 6.2 Kondisi LED biru tidak tampak menyala

<img src="../dokumentasi/experiment%201/WhatsApp%20Image%202026-10-17%20at%2014.15.12%20%281%29.jpeg" alt="Kit iMCLab dengan LED biru tidak tampak menyala sementara indikator merah dan hijau tetap menyala" width="360">

*Gambar 2. Perangkat yang sama pada kondisi LED biru tidak tampak menyala. Sumber: dokumentasi/experiment 1.*

**Analisis gambar:** Indikator merah dan hijau masih terlihat menyala, sedangkan LED biru tidak tampak menyala. Perbandingan dengan Gambar 1 menunjukkan perubahan kondisi indikator tanpa harus mematikan seluruh perangkat. Kondisi ini sesuai dengan pengaturan LED `LOW` pada cabang perintah `0`. Posisi piringan motor dalam foto tidak digunakan sebagai ukuran kecepatan atau sebagai bukti bahwa motor telah berhenti.

### 6.3 Pemetaan perintah pada program

| Masukan serial | Kondisi LED menurut kode | Nilai PWM menurut kode | Pesan serial yang diprogram |
| --- | --- | --- | --- |
| `1` | `HIGH` / menyala | 250 | `LED is ON !!!` |
| `0` | `LOW` / padam | 0 | `LED is OFF !!!` |

Tabel ini merupakan hasil pembacaan kode, bukan transkrip Serial Monitor. Nilai awal variabel `dutyCycle` adalah 200, tetapi fungsi `MotorOn()` menggantinya menjadi 250.

## 7. Pembahasan

Perubahan indikator memperlihatkan prinsip keluaran digital dengan dua keadaan. Pada program yang sama, pengendalian motor menggunakan PWM sehingga pengaturan keluaran motor tidak dilakukan hanya melalui pin arah. Kedua fungsi motor mempertahankan GPIO 27 pada `HIGH` dan GPIO 26 pada `LOW`; perbedaan kondisi ON dan OFF terletak pada nilai PWM. Dengan demikian, eksperimen ini mengimplementasikan satu arah kendali motor dan belum mencakup pembalikan arah.

Hubungan LED dan motor berasal dari pemanggilan fungsi dalam cabang perintah yang sama. LED yang menyala menunjukkan perintah keluaran aktif menurut program, tetapi tidak menjamin motor benar-benar berputar apabila terdapat masalah pada suplai, penggerak, atau beban mekanis.

Program mendeklarasikan `pin_rpm = 10` sebagai `INPUT_PULLUP` dan variabel `rev`, tetapi tidak menyediakan pembacaan pulsa maupun perhitungan RPM. Oleh karena itu, tidak terdapat dasar untuk menyatakan nilai kecepatan motor dalam satuan RPM. Program juga belum memuat penghentian otomatis apabila komunikasi serial terputus; keadaan keluaran mengikuti perintah terakhir yang diterima.

## 8. Keterbatasan dan Pengembangan

- Dokumentasi hanya berupa dua foto perangkat; pesan Serial Monitor dan urutan perintah belum direkam.
- Frekuensi serta duty cycle PWM merupakan konfigurasi program dan belum diverifikasi dengan alat ukur.
- Kecepatan, arus, torsi, waktu respons, dan jumlah pengulangan belum diukur.
- Pengembangan dapat dilakukan dengan merekam perintah dan keluaran serial, menguji beberapa nilai PWM, serta menambahkan pembacaan sensor putaran.

## 9. Kesimpulan

Modul dasar menyediakan kendali LED dan keluaran penggerak motor melalui dua karakter serial. Dokumentasi menunjukkan dua kondisi LED biru yang sesuai dengan rancangan ON/OFF, sedangkan kode menjelaskan pengaturan PWM sebesar 250 dan 0. Evaluasi yang tersedia masih bersifat fungsional dan visual; performa putaran motor belum diukur.

## 10. Sumber Data

- [Kode program basic_arduino.ino](basic_arduino/basic_arduino.ino).
- [Folder dokumentasi eksperimen 1](../dokumentasi/experiment%201/), sumber Gambar 1–2.

Laporan disusun melalui penelaahan kode dan dokumentasi yang tersedia, tanpa pengujian ulang perangkat saat penulisan.
