# Data

Dataset mentah TikTok **tidak disertakan di repository publik** karena file sumber memuat
atribut identitas akun/UID, URL profil, avatar, URL video, dan teks komentar pengguna.

Ringkasan alur data penelitian:
- 5.199 komentar mentah
- 4.987 komentar setelah pembersihan
- 4.706 komentar relevan
- 669 label manusia digunakan untuk pelatihan polaritas
- 1.266 pseudo-label final digunakan pada kondisi human+pseudo
- 150 pseudo-label diaudit
- 300 komentar digunakan sebagai uji tambahan (120 VALID untuk evaluasi biner)

File `results/data_counts.csv` berisi ringkasan jumlah tahap data tanpa mengekspos
identitas pengguna atau teks komentar mentah.

Jika repository ini dipakai untuk pemeriksaan internal kampus dan dataset mentah memang
wajib diserahkan, simpan dataset tersebut pada media privat/OneDrive kampus, bukan
repository GitHub publik.
