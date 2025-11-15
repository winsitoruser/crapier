# 🚀 Quick Start - Web Interface

## Langkah Cepat:

### 1. Install Dependencies
```bash
pip3 install -r requirements.txt
```

### 2. Pastikan file .env sudah ada
File `.env` harus berisi:
```
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_PHONE=+your_phone
```

### 3. Jalankan Web Server
```bash
python3 app.py
```

### 4. Buka Browser
Akses: **http://localhost:5000**

---

## 🎯 Cara Pakai:

1. **Masukkan username grup** (contoh: `python_indonesia`)
2. **Klik "Start Scraping"**
3. **Tunggu progress bar** selesai
4. **Download file** (Excel/CSV/JSON)

---

## 📸 Screenshot

Web interface akan menampilkan:
- ✅ Status autentikasi Telegram
- 📊 Progress bar real-time
- 📈 Jumlah member saat ini / total
- 👀 Preview 10 member pertama
- 📥 Button download untuk semua format

---

## ⚠️ Troubleshooting

### Port 5000 sudah dipakai?
Edit `app.py` line terakhir, ganti port:
```python
app.run(debug=True, host='0.0.0.0', port=8080)
```

### Error "Could not find the input entity"?
- Pastikan Anda sudah join ke grup tersebut
- Coba gunakan link lengkap: `https://t.me/namagrup`

### Pertama kali login?
- Web app akan meminta kode verifikasi
- Cek terminal/console, masukkan kode yang dikirim ke Telegram
- Setelah itu, session akan tersimpan

---

## 🔥 Tips:

- Gunakan **Chrome** atau **Firefox** untuk pengalaman terbaik
- Biarkan tab browser tetap terbuka saat scraping
- Untuk grup besar (>10k members), proses bisa 5-10 menit
- File hasil akan tersimpan di folder `output/`

Selamat mencoba! 🎉
