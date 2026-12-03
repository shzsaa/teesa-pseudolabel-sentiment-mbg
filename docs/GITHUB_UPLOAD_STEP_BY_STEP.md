# Step-by-step Upload ke GitHub

## A. Buat repository GitHub
1. Login ke GitHub.
2. Klik **New repository**.
3. Nama yang disarankan: `teesa-pseudolabel-sentiment-mbg`.
4. Description:
   `Source code and research artifacts for pseudo-label quality analysis on TikTok sentiment about Indonesia's Free Nutritious Meal Program (MBG).`
5. Pilih **Public** jika repository memang harus dapat diakses dosen/penguji.
6. Jangan centang "Add a README file", karena folder ini sudah punya README.
7. Klik **Create repository**.

## B. Upload dengan Git dari Windows PowerShell
Buka folder `Repo_Karya_Akhir_Teesa`, klik address bar File Explorer, ketik `powershell`, lalu Enter.

Cek Git:
```powershell
git --version
```

Jika nama/email Git belum pernah diatur:
```powershell
git config --global user.name "Teesa Shahnaz Triviraquetta"
git config --global user.email "EMAIL_GITHUB_KAMU"
```

Inisialisasi repository:
```powershell
git init
git branch -M main
git add .
git status
git commit -m "Initial commit: final thesis repository"
```

Hubungkan ke GitHub (ganti USERNAME dan URL repo):
```powershell
git remote add origin https://github.com/USERNAME/teesa-pseudolabel-sentiment-mbg.git
git push -u origin main
```

Saat diminta autentikasi, selesaikan login GitHub melalui browser / Git Credential Manager.

## C. Update setelah ada file baru
```powershell
git add .
git commit -m "Update final research artifacts"
git push
```

## D. Setelah upload
1. Refresh halaman GitHub.
2. Pastikan README tampil otomatis.
3. Buka beberapa folder dan file untuk memastikan tidak ada file rusak.
4. Ambil screenshot tampilan repository dan simpan ke folder `screenshots/`.
5. Commit dan push screenshot:
```powershell
git add screenshots
git commit -m "Add repository documentation screenshots"
git push
```

## Catatan
- Jangan upload `_packages`, `.venv`, `__pycache__`, file sementara, dan cache Python.
- Jangan upload dataset mentah TikTok yang memuat username/UID/avatar/profile URL ke repository publik.
- Jangan upload kumpulan paper/jurnal berhak cipta ke repository.
