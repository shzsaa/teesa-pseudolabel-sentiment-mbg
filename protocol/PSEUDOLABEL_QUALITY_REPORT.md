# Kualitas pseudo-label sebelum dan sesudah filtering

| stage | n | correct | exact_agreement | EXCLUDE_count | EXCLUDE_rate | polarity_error_count | polarity_error_rate | human_VALID | conditional_polarity_precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BEFORE_eligibility | 100 | 49 | 0.49 | 40 | 0.4 | 11 | 0.11 | 60 | 0.816667 |
| AFTER_eligibility | 150 | 60 | 0.4 | 81 | 0.54 | 9 | 0.06 | 69 | 0.869565 |

Audit akhir150:60/150 tepat (40%),81/150 EXCLUDE (54%),9/150 salah polaritas (6%). Precision pseudo NEGATIF32/100=32%; POSITIF28/50=56%. Conditional precision pada human VALID60/69=86.96%; ini **bukan** overall accuracy40%. Audit awal49% tepat,40% EXCLUDE,11% salah polaritas; conditional49/60=81.67%. Ketepatan polaritas bersyarat dapat tampak tinggi sambil banyak komentar sebenarnya tidak layak diklasifikasikan.

| stage | metric | numerator | denominator | estimate | CI95_low | CI95_high | method |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BEFORE_eligibility | overall_correct_pseudo | 49 | 100 | 0.49 | 0.39422 | 0.58652 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | EXCLUDE_rate | 40 | 100 | 0.4 | 0.309401 | 0.497997 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | polarity_error_rate | 11 | 100 | 0.11 | 0.062542 | 0.186313 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | precision_NEGATIF | 36 | 70 | 0.514286 | 0.399544 | 0.627541 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | precision_POSITIF | 13 | 30 | 0.433333 | 0.273775 | 0.608027 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | conditional_polarity_precision | 49 | 60 | 0.816667 | 0.700802 | 0.894422 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | conditional_precision_NEGATIF | 36 | 38 | 0.947368 | 0.827145 | 0.985446 | Wilson binomial interval; overall sample-mix descriptive |
| BEFORE_eligibility | conditional_precision_POSITIF | 13 | 22 | 0.590909 | 0.387348 | 0.767442 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | overall_correct_pseudo | 60 | 150 | 0.4 | 0.325043 | 0.479951 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | EXCLUDE_rate | 81 | 150 | 0.54 | 0.460238 | 0.617764 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | polarity_error_rate | 9 | 150 | 0.06 | 0.031884 | 0.11009 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | precision_NEGATIF | 32 | 100 | 0.32 | 0.236691 | 0.416626 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | precision_POSITIF | 28 | 50 | 0.56 | 0.42306 | 0.688378 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | conditional_polarity_precision | 60 | 69 | 0.869565 | 0.770317 | 0.929834 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | conditional_precision_NEGATIF | 32 | 37 | 0.864865 | 0.720226 | 0.940867 | Wilson binomial interval; overall sample-mix descriptive |
| AFTER_eligibility | conditional_precision_POSITIF | 28 | 32 | 0.875 | 0.719317 | 0.950299 | Wilson binomial interval; overall sample-mix descriptive |

| metric | before | after | difference_after_minus_before | odds_ratio_before_vs_after | p_value | interpretation | p_Holm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| exact_agreement | 0.49 | 0.4 | -0.09 | 1.441176 | 0.193028 | Exploratory unpaired comparison; different class sampling fractions and shared videos prevent causal attribution | 0.324023 |
| EXCLUDE_rate | 0.4 | 0.54 | 0.14 | 0.567901 | 0.038583 | Exploratory unpaired comparison; different class sampling fractions and shared videos prevent causal attribution | 0.115748 |
| polarity_error_rate | 0.11 | 0.06 | -0.05 | 1.93633 | 0.162011 | Exploratory unpaired comparison; different class sampling fractions and shared videos prevent causal attribution | 0.324023 |

Angka conditional per kelas pada audit awal: NEGATIF36/38=94.74% dan POSITIF13/22=59.09%; keduanya mengeluarkan EXCLUDE dari denominator. Angka overall precision awal yang menghitung EXCLUDE sebagai kesalahan adalah36/70=51.43% dan13/30=43.33%. Audit akhir conditional NEGATIF32/37=86.49%, POSITIF28/32=87.50%.

Wilson95% CI disediakan untuk proporsi. Karena audit final disampling100 predicted NEGATIF/50 predicted POSITIF, overall40% adalah proporsi sampel yang komposisinya ditentukan desain, bukan otomatis estimasi seluruh1429 pseudo. Sheet design_weighted_sensitivity memberi estimasi berbobot kelas final dan bootstrap berstrata5000,seed42; interval ini juga tidak mewakili populasi TikTok. Precision tiap predicted class memiliki denominator100/50; EXCLUDE dihitung sebagai pseudo yang tidak benar, bukan dibuang dari denominator precision.

Perbandingan before/after memakai Fisher dua sisi dan Holm untuk3 indikator. Sampel berbeda, komposisi predicted-class berbeda (awal70/30 vs100/50), serta video sumber beririsan. Uji ini eksploratif dengan asumsi antarunit yang terbatas; tidak mengidentifikasi efek kausal filtering. Hasil yang diamati tidak mendukung klaim bahwa filtering telah meningkatkan overall correctness: proporsi tepat turun9 poin dan EXCLUDE naik14 poin, sedangkan salah polaritas turun5 poin. Peningkatan conditional precision saja tidak membuktikan keberhasilan seleksi eligibility. Jangan menyamakan tidak signifikan dengan bukti kesetaraan.

Referensi metode: [SciPy Fisher exact](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html), [SciPy binomial intervals](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html). Nilai mentah manusia tidak diubah; pemetaan positive/negative/e disahkan pengguna dan dicatat pada validation workbook.
