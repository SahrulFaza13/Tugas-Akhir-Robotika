# Floating Hand Gesture

Floating Hand Gesture mengubah genggaman tangan di depan webcam menjadi joystick virtual untuk robot dua roda. MediaPipe mengekstrak 21 landmark tangan, lalu model MLP mengklasifikasikan gestur. Saat tangan menggenggam, posisi awal telapak menjadi titik netral. Pergeseran tangan di luar zona netral menentukan arah dan PWM roda kiri serta kanan.

Monitor OpenCV menampilkan kerangka tangan, gestur, skor keyakinan, FPS, latensi inferensi, dan PWM. Saat ESP32 terhubung, monitor juga menampilkan status penguncian serta balasan serial.

## Dokumentasi UAS

Presentasi, video demonstrasi, dan draf laporan tersedia di [folder Dokumentasi UAS di Google Drive](https://drive.google.com/drive/folders/1BtarR7vKbHBuY_EW2t3U6r4_RIilNQCD).

## Persiapan

- Python 3.14 dan `uv` untuk menyiapkan lingkungan proyek.
- Webcam dan sesi desktop untuk membuka jendela OpenCV. File video lokal juga bisa dipakai untuk simulasi.
- Jupyter atau VS Code dengan dukungan notebook untuk pelatihan, kontrol robot, dan uji motor.
- ESP32, driver motor dengan input arah dan PWM, dua motor, serta kabel USB data untuk mode robot. Sketch memakai Arduino core ESP32 3.x.

Jalankan dari folder utama proyek.

```powershell
uv sync --locked
```

Untuk notebook, daftarkan kernel proyek lalu pilih **floatingProject** saat membuka notebook.

```powershell
uv run --locked python -m ipykernel install --user --name floatingProject --display-name floatingProject
```

## Jalankan simulasi

Gunakan model yang tersedia di folder [`models/`](models/) untuk langsung mencoba monitor.

```powershell
uv run --locked floating-hand-gesture --source 0
```

Ganti `0` dengan indeks webcam yang dipakai atau dengan path video untuk memutar rekaman.

```powershell
uv run --locked floating-hand-gesture --source "D:\video\uji-gestur.mp4"
```

### Gestur dan tombol

| Input | Respons |
| --- | --- |
| Genggaman (`Closed_Fist`) | Menetapkan posisi netral. Geser tangan ke atas atau bawah untuk maju atau mundur, dan ke kiri atau kanan untuk berbelok. |
| Telapak terbuka (`Open_Palm`) | Melepas joystick dan mengembalikan PWM ke nol. |
| Dua jari (`Victory`) atau tangan hilang | Mengembalikan PWM ke nol. |
| `R` | Mengatur ulang titik netral dan menghentikan keluaran saat itu. |
| `A` | Membuka kunci kontrol robot. |
| `Spasi` | Menghentikan dan mengunci kontrol robot. |
| `Q` atau `Esc` | Menutup monitor. |

Fokuskan jendela monitor saat memakai tombol keyboard.

## Kendalikan robot dengan ESP32

1. Buka [sketch FloatingHandJoystick](firmware/FloatingHandJoystick/FloatingHandJoystick.ino) di Arduino IDE. Pilih board dan port ESP32 yang sesuai, lalu unggah sketch.
2. Cocokkan input driver motor dengan pin di bawah. Angkat roda untuk uji pertama dan tutup Serial Monitor Arduino agar port bisa dibuka dari Python.
3. Buka [uji_motor_esp32.ipynb](notebooks/uji_motor_esp32.ipynb) dengan kernel **floatingProject**. Isi `PORT` sesuai perangkat, misalnya `"COM4"`, lalu jalankan sel uji koneksi. Untuk memberi pulsa pada satu roda, pilih `RODA`, atur `PWM_UJI`, dan ubah `JALANKAN_UJI` menjadi `True` sesuai petunjuk notebook.
4. Buka [camera_monitor.ipynb](notebooks/camera_monitor.ipynb). Di sel **Pengaturan**, isi `SOURCE` dengan indeks webcam dan `SERIAL_PORT` dengan port ESP32. Sesuaikan `PWM_LIMIT` berdasarkan uji motor. Gunakan `SERIAL_PORT = None` untuk simulasi lewat notebook.
5. Jalankan sel **Mulai monitor**. Setelah ESP32 membalas `OK STOP`, fokuskan jendela dan tekan `A`. Genggam tangan untuk menetapkan titik netral, lalu geser keluar dari zona netral.

| Roda | GPIO maju | GPIO mundur | GPIO PWM / enable |
| --- | ---: | ---: | ---: |
| Kiri | 22 | 23 | 21 |
| Kanan | 17 | 18 | 16 |

Komunikasi serial memakai 115200 baud. Firmware menerima `M <kiri> <kanan>` dengan nilai bertanda dari −255 hingga 255, serta `STOP` untuk menghentikan motor. Watchdog menghentikan motor setelah 400 ms tanpa perintah gerak baru saat motor sedang berjalan.

## Latih ulang model

Jalankan [model_train.ipynb](notebooks/model_train.ipynb) dari awal dengan kernel **floatingProject**. Notebook membaca gambar dari `dataset/Train/`, `dataset/Val/`, dan `dataset/Test/`. Setiap split memakai folder kelas `rock` (`Closed_Fist`), `paper` (`Open_Palm`), dan `scissors` (`Victory`). Jika seluruh gambar ada di `Train`, notebook membuat split stratifikasi 70/15/15.

Notebook memeriksa duplikat, mengekstrak landmark, melatih MLP, memilih ambang di set validasi, dan mengevaluasi hasil di set uji. Hasil pelatihan disimpan ke `models/landmark_mlp.joblib` untuk dimuat monitor bersama aset MediaPipe `models/gesture_recognizer.task`.

Output tersimpan di notebook mencatat akurasi **93,01%** dan macro F1 **0,9607** pada 329 gambar uji. Angka ini mengukur klasifikasi gestur pada gambar uji.

## Struktur proyek

| Lokasi | Isi |
| --- | --- |
| [`src/floating_hand_gesture/`](src/floating_hand_gesture/) | Inferensi gestur, joystick virtual, monitor, dan komunikasi serial. |
| [`firmware/`](firmware/) | Sketch ESP32 untuk kontrol dua motor. |
| [`notebooks/`](notebooks/) | Pelatihan model, monitor kamera, dan uji motor. |
| [`dataset/`](dataset/) | Gambar gestur tangan untuk pelatihan dan evaluasi. |
| [`models/`](models/) | Aset MediaPipe dan model MLP hasil pelatihan. |
