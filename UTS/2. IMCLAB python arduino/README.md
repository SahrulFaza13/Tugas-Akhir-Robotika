# Laporan Riset Modul 2: IMCLAB Python Arduino

**Topik:** Antarmuka Python untuk kendali PWM motor DC dan pembacaan status ESP32 melalui USB serial.  
**Sumber pengamatan:** Notebook, program ESP32, dan dokumentasi eksperimen bertanggal 17 Oktober 2026.

## 1. Ringkasan Riset

Eksperimen ini mengembangkan kendali serial menjadi panel interaktif berbasis Python di Jupyter Notebook. Pengguna dapat memilih port USB, mengatur nilai PWM, mengaktifkan keluaran motor, menaikkan atau menurunkan nilai PWM, serta mengirim perintah STOP. ESP32 mengirimkan status yang kemudian ditampilkan pada panel.

Tangkapan layar menunjukkan komunikasi dengan board pada `COM4`, nilai PWM `0/255`, indikator LED `OFF`, dan status kesalahan `NONE`. Bukti tersebut mendukung keberhasilan komunikasi dua arah pada kondisi keluaran nol. Kemampuan mengatur PWM serta mekanisme penghentian ketika perintah terhenti tersedia dalam kode, tetapi dokumentasi yang diberikan belum menunjukkan pengujian semua fitur tersebut.

## 2. Tujuan dan Pertanyaan Riset

Tujuan eksperimen adalah membangun antarmuka yang memisahkan nilai perintah pengguna dari status keluaran yang dilaporkan board, sekaligus menyediakan penghentian keluaran ketika komunikasi kendali tidak diperbarui.

Pertanyaan riset yang dikaji adalah:

1. Bagaimana Python mengirim nilai PWM dan menampilkan balasan ESP32?
2. Informasi apa yang dapat dibuktikan dari status pada panel?
3. Bagaimana program menangani terhentinya aliran perintah?

## 3. Dasar Kerja Sistem

```text
Panel ipywidgets di Jupyter
            | target PWM melalui antrean
            v
Thread komunikasi Python / pyserial
            | PWM:<nilai> diakhiri newline, setiap 0,5 detik
            v
          ESP32 ------> LED dan penggerak motor DC
            |
            `-- STATE,PWM,<duty>,<led>,<fault> --> panel status Python
```

Nilai PWM memakai rentang 0–255. Persentase yang ditampilkan panel dihitung dari `nilai / 255 × 100%`. Data ini menunjukkan keadaan keluaran menurut firmware, bukan pembacaan sensor putaran motor.

## 4. Alat, Perangkat Lunak, dan Parameter

| Komponen / parameter | Konfigurasi |
| --- | --- |
| Perangkat | ESP32, kit iMCLab, penggerak dan motor DC, kabel USB |
| Antarmuka | [motor_control.ipynb](motor_control.ipynb) |
| Pustaka Python utama | `pyserial`, `ipywidgets`, dan `IPython.display` |
| Program board | [python_arduino.ino](python_arduino/python_arduino.ino) |
| LED / arah motor / enable | GPIO 2 / GPIO 27 dan 26 / GPIO 12 |
| Serial | 115.200 baud |
| PWM | 30 kHz, resolusi 8 bit, rentang perintah 0–255 |
| Nilai ON bawaan | 200, sekitar 78,4% |
| Langkah perubahan | 10 satuan PWM |
| Pengiriman ulang dari Python | Setiap 0,5 detik saat thread berjalan |
| Batas waktu firmware | 2.000 ms sejak perintah valid terakhir, ketika PWM > 0 |
| Laporan berkala firmware | Setiap 1.000 ms, juga setelah penerimaan perintah valid |

Keluaran instalasi yang tersimpan dalam notebook mencatat Python 3.11 pada platform `win-amd64`, `pyserial` 3.5, dan `ipywidgets` 8.1.9. Ini merupakan catatan lingkungan pada notebook, bukan pemeriksaan ulang lingkungan komputer saat penyusunan laporan.

## 5. Metode Eksperimen

Prosedur penggunaan berikut mengikuti implementasi pada notebook dan firmware.

1. Mengunggah program `python_arduino.ino` ke ESP32.
2. Menutup Serial Monitor agar port USB dapat digunakan oleh Python.
3. Membuka notebook dan menjalankan sel persiapan pustaka serta panel kontrol.
4. Memilih port perangkat, kemudian menekan **Connect**. Pada dokumentasi, port yang digunakan adalah `COM4`.
5. Memeriksa balasan board sebelum mengaktifkan kendali. Panel menunggu format status PWM yang sesuai.
6. Mengatur **Target PWM**, lalu menekan **Apply PWM**, atau menggunakan **ON**, **Speed +10**, dan **Speed -10**.
7. Membandingkan nilai target dengan **Board PWM**, **LED drive indicator**, dan **Board fault**.
8. Menekan **STOP** untuk mengirim PWM nol, kemudian **Disconnect** untuk menutup komunikasi.

Langkah 1–8 menjelaskan prosedur berdasarkan kode. Dokumentasi hasil yang tersedia hanya menangkap panel dalam keadaan tersambung dengan PWM nol.

## 6. Hasil dan Dokumentasi

![Panel Python terhubung ke COM4 dengan PWM nol, LED OFF, dan fault NONE](../dokumentasi/experiment%202/Screenshot%202026-10-17%20151909.png)

*Gambar 1. Panel kendali Python pada Jupyter dengan balasan ESP32 melalui COM4. Sumber: dokumentasi/experiment 2.*

**Analisis gambar:** Tulisan `Board responding (PWM) on COM4` menunjukkan bahwa panel telah memproses balasan board dalam format yang dikenali. Nilai **Target PWM** dan **Board PWM** sama-sama nol. Status LED menunjukkan `OFF`, sedangkan status kesalahan menunjukkan `NONE`. Baris terakhir memperlihatkan paket `STATE,PWM,0,0,NONE`, sehingga tampilan status dapat ditelusuri ke isi balasan serial.

| Informasi yang terlihat | Hasil pada dokumentasi | Makna |
| --- | --- | --- |
| Port | `COM4` | Port komunikasi yang digunakan panel |
| Status komunikasi | `Board responding (PWM)` | Balasan board berhasil dikenali |
| Target PWM | 0 | Nilai perintah pada antarmuka |
| Board PWM | `0/255 (0.0%)` | Nilai PWM yang dilaporkan firmware |
| Indikator LED | `OFF` | Keadaan LED menurut balasan firmware |
| Kesalahan board | `NONE` | Tidak ada fault yang dilaporkan saat gambar diambil |
| Paket status | `STATE,PWM,0,0,NONE` | Data serial yang mendasari tampilan |

Tangkapan layar ini belum membuktikan respons pada PWM nonnol, putaran motor, maupun keberhasilan penghentian akibat timeout.

## 7. Analisis Implementasi dan Hasil

### 7.1 Komunikasi dua arah

Python mengirim perintah absolut seperti `PWM:200\n`. ESP32 memeriksa format serta rentang nilai, menerapkan keluaran, lalu mengirim status. Antarmuka memperbarui **Board PWM** berdasarkan paket status, sehingga nilai yang diketik pengguna dapat dibedakan dari nilai yang telah dilaporkan board. Pada dokumentasi, kedua nilai konsisten pada nol.

Firmware juga menerima perintah `1`, `0`, `+`, dan `-`. Namun, panel Python menggunakan perintah PWM absolut. Pendekatan ini membuat pengiriman ulang nilai yang sama tetap meminta keluaran yang sama, tanpa terus menambah atau mengurangi PWM setiap kali pesan diulang.

### 7.2 Pengiriman berkala dan penghentian keluaran

Thread Python mengirim ulang target setiap 0,5 detik sebagai pembaruan kendali berkala. Firmware memiliki batas waktu 2 detik ketika keluaran aktif. Jika tidak ada perintah valid selama batas tersebut, firmware memanggil `applyMotor(0)` dan menetapkan fault `COMMAND_TIMEOUT`.

Setelah timeout, perintah positif ditolak sampai perintah nol diterima untuk menghapus fault. Panel menyediakan tombol STOP untuk mengirim nol. Ini merupakan mekanisme yang dapat ditelusuri pada kode; tidak tersedia rekaman pengujian putus komunikasi untuk mengukur waktu berhenti fisik motor atau memverifikasi skenario tersebut pada perangkat.

### 7.3 Arti indikator dan batas pengukuran

Pada firmware, indikator LED dinyalakan ketika `dutyCycle > 0`. Dengan demikian, indikator merepresentasikan aktivasi keluaran penggerak. Tulisan `Actual RPM is not measured` pada panel sesuai dengan implementasi: tidak terdapat pembacaan sensor RPM. Nilai PWM 200, misalnya, berarti perintah sekitar 78,4% dari skala PWM, bukan 200 RPM ataupun jaminan kecepatan tertentu.

### 7.4 Konsistensi rentang nilai

Panel dan parser perintah `PWM:` membatasi nilai sampai 255, sesuai resolusi 8 bit. Namun, fungsi internal `applyMotor()` masih menuliskan batas atas 300 pada `constrain()`. Jalur perintah saat ini membatasi masukan sebelum mencapai fungsi tersebut, tetapi batas internal ini perlu diselaraskan jika program dikembangkan agar seluruh lapisan tetap memakai rentang 0–255.

## 8. Keterbatasan dan Usulan Pengujian

| Aspek | Status bukti yang tersedia | Pengujian lanjutan |
| --- | --- | --- |
| Komunikasi dan balasan PWM nol | Terlihat pada Gambar 1 | Mengulang sambung–putus pada beberapa sesi |
| Pengaturan PWM nonnol | Diimplementasikan; belum terlihat pada gambar | Merekam target dan balasan untuk beberapa nilai |
| Tombol STOP | Diimplementasikan; proses penekanannya belum terekam | Merekam transisi PWM aktif menuju nol |
| Timeout 2 detik | Diimplementasikan; belum diuji dalam dokumentasi | Menghentikan pengiriman berkala dan merekam fault |
| Kecepatan motor | Tidak diukur | Menambahkan sensor dan mencatat RPM |

Jumlah pengulangan, latensi perintah, dan kesalahan komunikasi belum tersedia sebagai data kuantitatif.

## 9. Kesimpulan

Panel Python telah terdokumentasi menerima balasan status ESP32 melalui `COM4` pada kondisi PWM nol, LED OFF, dan fault NONE. Implementasi menyediakan pengaturan PWM serta mekanisme timeout berbasis pembaruan perintah. Evaluasi fitur PWM aktif dan penghentian otomatis masih memerlukan dokumentasi pengujian tambahan; kecepatan aktual motor belum diukur.

## 10. Sumber Data

- [Notebook motor_control.ipynb](motor_control.ipynb), sumber antarmuka, alur komunikasi, dan keluaran instalasi tersimpan.
- [Kode program python_arduino.ino](python_arduino/python_arduino.ino), sumber protokol dan pengaturan keluaran.
- [Folder dokumentasi eksperimen 2](../dokumentasi/experiment%202/), sumber Gambar 1.

Laporan disusun melalui penelaahan artefak yang tersedia, tanpa menjalankan ulang notebook atau menguji perangkat saat penulisan.
