# Kualitas Pseudo-Label pada Analisis Sentimen TikTok Program Makan Bergizi Gratis

Repository karya akhir Teesa Shahnaz Triviraquetta untuk penelitian kualitas
*pseudo-label* pada analisis sentimen komentar TikTok mengenai Program Makan Bergizi
Gratis (MBG).

## Ringkasan penelitian

Alur data penelitian dimulai dari 5.199 komentar mentah, menjadi 4.987 komentar setelah
pembersihan, dan 4.706 komentar relevan. Pelatihan polaritas menggunakan 669 label
manusia dan 1.266 *pseudo-label* final.

Audit terstratifikasi terhadap 150 *pseudo-label* final menghasilkan estimasi:
- 58,24% label tepat
- 38,78% seharusnya EXCLUDE
- 2,97% salah polaritas

Pada 120 komentar valid dari uji tambahan:
- MNB Macro F1: 0,557 → 0,737
- SVM Macro F1: 0,594 → 0,634
- RF Macro F1: 0,576 → 0,563

Evaluasi *end-to-end* MNB human+pseudo menghasilkan 190/300 keputusan benar,
dibandingkan 184/300 pada baseline mayoritas.

## Struktur repository

```text
Repo_Karya_Akhir_Teesa/
├── src/           # Source code analisis, audit, validasi, dan reporting
├── notebooks/     # Notebook analisis final
├── models/        # Model final/locked yang relevan
├── figures/       # Gambar hasil penelitian yang mendukung paper
├── results/       # Ringkasan metrik dan hasil statistik tanpa raw comment text
├── protocol/      # Locked analysis plan, freeze protocol, dan laporan kualitas
├── data/          # Dokumentasi data (raw data tidak dipublikasikan)
├── docs/          # Installer URL dan panduan upload GitHub
├── screenshots/   # Bukti screenshot repository setelah upload
├── requirements.txt
└── README.md
```

## Menjalankan environment

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Notebook utama:
`notebooks/TA_Teesa_REVISION_ANALYSIS.ipynb`

## Catatan privasi data

Repository publik ini tidak menyertakan dataset mentah TikTok karena sumber asli
memuat atribut identitas akun, UID, URL profil/avatar/video, dan teks komentar pengguna.
Repository berisi source code, model, figure, protocol, dan ringkasan hasil yang menjadi
dasar penyusunan paper.

## Keterbatasan penelitian

Data berasal dari 11 video TikTok yang sumbernya masih beririsan antara subset.
Karena itu, generalisasi ke video TikTok baru belum diuji secara independen.

## Dokumentasi

- Panduan instalasi: `docs/INSTALLER_URLS.md`
- Panduan upload GitHub: `docs/GITHUB_UPLOAD_STEP_BY_STEP.md`
- Ringkasan data: `data/README.md`
