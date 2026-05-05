# Shopee Flash Sale Bot (Updated 2025)

Bot otomatis untuk membeli item Flash Sale di Shopee Web (shopee.co.id) menggunakan Python + Selenium.

---

## ✅ Perubahan di Versi Ini (vs Versi Asli)

| # | Perubahan | Keterangan |
|---|---|---|
| 1 | **ChromeDriver otomatis** | Tidak perlu download manual. `undetected-chromedriver` mengelola semuanya |
| 2 | **Anti-bot Shopee** | Ditambahkan flag `--disable-blink-features=AutomationControlled` + inject `navigator.webdriver = undefined` |
| 3 | **Selector multi-fallback** | Tombol Beli, Checkout, Variasi produk menggunakan banyak selector cadangan agar tahan update Shopee |
| 4 | **Cek login lebih robust** | Menggunakan beberapa class/XPath + fallback cookie `SPC_U` |
| 5 | **Versi library diperbaiki** | `selenium==4.11.2`, `selenium-wire==5.1.0`, `undetected-chromedriver==3.5.5`, `blinker==1.7.0` |
| 6 | **Bug fix writeFileJson** | File ditulis ke path yang benar (bukan hardcode `sample.json`) |
| 7 | **Penanganan error lebih baik** | Setiap langkah punya try/except + pesan error yang jelas |

---

## 📋 Persyaratan

- Python **3.9 – 3.11** (disarankan 3.10)
- Google Chrome (versi terbaru)
- pip

---

## 🚀 Cara Pakai

### 1. Install dependensi
```bash
pip install -r requirements.txt
```

### 2. Ambil Session Cookies dari Shopee

Session diambil dalam format JSON dari browser yang sudah login ke Shopee.

**Cara Ambil Session (Chrome):**
1. Buka [shopee.co.id](https://shopee.co.id) dan login akun kamu
2. Tekan **F12** → tab **Application** → **Cookies** → `https://shopee.co.id`
3. Salin semua cookies ke file JSON

**Cara lebih mudah (Extension):**
- Install extension **"EditThisCookie"** atau **"Cookie-Editor"** di Chrome
- Kunjungi shopee.co.id (pastikan sudah login)
- Klik extension → **Export** → Pilih format **JSON**
- Simpan sebagai file `.json` di folder `sessions/`  
  Contoh: `sessions/akun1.json`

### 3. Jalankan Bot
```bash
python main.py
```

### 4. Ikuti Menu
```
1. START COUNTDOWN   → mulai bot (pilih session & URL dulu di Options)
2. OPTIONS           → set session & URL Flash Sale
3. RESET             → hapus session & URL yang tersimpan
4. EXIT              → keluar
```

---

## ⚠️ Catatan Penting

- **Shopee aktif memperbarui anti-bot** — bot ini mungkin perlu dicek ulang selector-nya secara berkala
- Jika bot gagal klik tombol "Beli", buka **F12 → Inspect** tombol tersebut dan cari class atau teks yang sesuai, lalu update `get_buy_button_selectors()` di `lib/driverExecutor.py`
- Jangan logout dari Shopee di browser saat menggunakan bot — akan merusak session
- Untuk keamanan akun, gunakan akun kedua / akun testing

---

## 🛠️ Troubleshooting

| Masalah | Solusi |
|---|---|
| `ChromeDriver not found` | Pastikan `undetected-chromedriver` terinstall: `pip install undetected-chromedriver==3.5.5` |
| Gagal login / loop terus | Export ulang session cookies dari browser, simpan ke `sessions/` |
| Tombol Beli tidak ditemukan | Shopee mungkin update UI, cek selector di DevTools dan update `get_buy_button_selectors()` |
| `blinker` error | Jalankan: `pip install blinker==1.7.0 --force-reinstall` |
| CAPTCHA muncul | Selesaikan manual di jendela Chrome yang terbuka, bot akan otomatis lanjut |

---

## 📁 Struktur File

```
Shopee-flashsale-bot/
├── main.py               ← entry point
├── requirements.txt      ← daftar library
├── config/
│   └── index.json        ← pengaturan bot (session, url, dll)
├── sessions/             ← simpan file session .json di sini
│   └── (akun_kamu.json)
├── lib/
│   ├── definitions.py    ← menu & pengaturan
│   ├── driverExecutor.py ← logika utama bot
│   ├── moduleChecker.py  ← cek & install library
│   └── utils.py          ← helper functions
└── lang/
    └── en-US.json
```

---

*Untuk keperluan edukasi. Gunakan dengan bijak.*
