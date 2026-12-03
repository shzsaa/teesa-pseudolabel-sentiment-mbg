"""Reports and evidence packaging, without fitting on either test."""
from pathlib import Path
import sys,json,hashlib,shutil
OUT=Path('revision_v2_local');sys.path[:0]=[str(OUT/'_packages'),str(OUT)]
import pandas as pd,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support,accuracy_score,balanced_accuracy_score,f1_score
import final_analysis as f
E=f.EVID

def final_eligibility_oof(elig):
 model,_=f.rt.models();cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=42);y=elig.eligibility.to_numpy();prob=cross_val_predict(model,elig.text.to_list(),y,cv=cv,method='predict_proba',n_jobs=1)[:,list(np.unique(y)).index('EXCLUDE')];rows=[]
 for t in [.30,.35,.40,.45,.50,.55,.60]:
  p=np.where(prob>=t,'EXCLUDE','VALID');pr,rc,ff,ss=precision_recall_fscore_support(y,p,labels=['EXCLUDE','VALID'],zero_division=0);cm=confusion_matrix(y,p,labels=['VALID','EXCLUDE']);rows.append({'threshold':t,'n':len(y),'Accuracy':accuracy_score(y,p),'Balanced Accuracy':balanced_accuracy_score(y,p),'Macro F1':f1_score(y,p,average='macro'),'precision_EXCLUDE':pr[0],'recall_EXCLUDE':rc[0],'F1_EXCLUDE':ff[0],'precision_VALID':pr[1],'recall_VALID':rc[1],'F1_VALID':ff[1],'predicted_EXCLUDE':int((p=='EXCLUDE').sum()),'predicted_VALID':int((p=='VALID').sum()),'VALID_wrongly_rejected':int(cm[0,1]),'EXCLUDE_wrongly_accepted':int(cm[1,0]),'VALID_coverage':float((p=='VALID').mean()),'VALID_retention':rc[1],'selection':'development sensitivity only; frozen0.40 unchanged, not selected from test'})
  if t in [.4,.5]:f.draw_cm(cm,['VALID','EXCLUDE'],['VALID','EXCLUDE'],f'Eligibility human-only OOF n={len(y)}; threshold {t:.2f}',E/f'eligibility_cm_t{int(100*t):03d}.png')
 d=pd.DataFrame(rows);d.to_csv(OUT/'final_eligibility_threshold_results.csv',index=False,encoding='utf-8-sig');pd.DataFrame({'comment_id':elig.comment_id,'human_eligibility':y,'OOF_prob_EXCLUDE':prob}).to_csv(OUT/'final_eligibility_oof_predictions.csv',index=False,encoding='utf-8-sig')
 fig,ax=plt.subplots(figsize=(9,5))
 for key in ['precision_EXCLUDE','recall_EXCLUDE','VALID_coverage','VALID_retention']:ax.plot(d.threshold,d[key],marker='o',label=key)
 ax.set(xlabel='P(EXCLUDE) threshold',ylabel='Rate',ylim=(0,1),title=f'Human-only OOF after pending quarantine (n={len(y)})\nFrozen0.40 retained; no test-based selection');ax.legend();fig.tight_layout();fig.savefig(E/'eligibility_threshold_chart.png',dpi=180);plt.close(fig)
 return d


def render(state):
 if (OUT/'PENDING_HUMAN_DECISIONS_APPLIED.xlsx').exists():
  raise RuntimeError('Human adjudications applied. Use freeze_reports.render_freeze(); legacy report renderer must not overwrite frozen results.')
 s=state;primary=s['results'][s['results'].primary_model];mainnames=set(primary.model);ci=s['ci'][s['ci'].unit.eq('comment_IID_assumption')&s['ci'].model.isin(mainnames)];mci=ci[ci.metric.eq('Macro F1')];ab=s['ablation'][s['ablation'].scenario.isin(['A0','A1','A2','A3','A4'])];q=s['quantity'];pending=pd.read_excel(OUT/'PENDING_HUMAN_DECISIONS.xlsx',sheet_name='pending');ef=s['eligibility_test'].iloc[0];best=s['results'].sort_values('Macro F1',ascending=False).iloc[0];rn=lambda d:d.round(6)
 # Post-annotation snapshot trace, with frozen1429 still immutable.
 frozen=f.rp.load_csv('PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv');effective=s['pseudo'];oldmap=frozen.set_index('comment_id').pseudo_label.to_dict();newmap=effective.set_index('comment_id').pseudo_label.to_dict();delta=[]
 for cid in sorted(set(oldmap)|set(newmap)):
  a=oldmap.get(cid,'');b=newmap.get(cid,'');delta.append({'comment_id':cid,'frozen_1429_label':a,'post_annotation_training_label':b,'change':'REMOVED' if not b else 'ADDED' if not a else 'LABEL_CHANGED_BY_LOCKED_HELPER_REFIT' if a!=b else 'RETAINED','note':'Frozen artifact not overwritten; all audit150 held out, pending cases withheld, same helper configurations and0.40/0.60 rules; no additional-test outcome used'})
 f.book('post_annotation_pseudo_training_reconciliation.xlsx',{'per_ID':pd.DataFrame(delta),'counts':pd.DataFrame([{'stage':'frozen_pseudo_audited_artifact','n':1429},{'stage':'after_all150_audit_ID_holdout_reference','n':len(f.rp.load_csv('frozen_pseudo_after_audit_holdout_REFERENCE.csv'))},{'stage':'after_pending_safe_helper_refit_same_rules','n':len(effective)}])})
 # Keep original and additional results visibly separate; no pooled score.
 definition=s['test_definitions'];conditional=s['end_to_end'][s['end_to_end'].model.isin(mainnames)]
 report=f'''# FINAL REVISION ANALYSIS REPORT

## 1. Canonical Data

Master tetap4706 ID; registry historis849 ID/850 keputusan manusia. Registry gabungan aktif memuat1399 ID manusia (849historical+150audit+300additional+100original test) dengan role flags eksplisit;1399 bukan jumlah data training. Frozen eligibility840 dan polarity667 tetap disimpan sebagai provenance tahap sebelumnya. Untuk tahap final, MBG2481 dan MBG3362 termasuk daftar draft belum disahkan meskipun mempunyai label pada sumber historis lain; keduanya ditahan secara konservatif. Fitting final memakai{len(s['human'])} polarities (508 NEGATIF/157 POSITIF) dan{len(s['elig'])} eligibility (665 VALID/173 EXCLUDE). Tidak ada label manusia yang diedit.

Frozen pseudo1429 (1232 NEGATIF/197 POSITIF) adalah objek audit manusia. Semua150 record audit baru ditahan dari augmentasi dan label audit tidak dimasukkan ke training. Reference setelah holdout1279; helper direproduksi pada human665/eligibility838 dengan parameter dan rules **tetap**0.40/0.60, menghasilkan current pseudo{len(s['pseudo'])} (1119 NEGATIF/147 POSITIF). Input candidate3169 setelah audit holdout/pending HS quarantine. Per-ID trail ada di post_annotation_pseudo_training_reconciliation.xlsx. Kualitas audit1429 tidak diasumsikan sebagai kualitas pasti pseudo1266/fold-local variants.

Parameter dipilih pada development manusia historis, lalu dikunci: MNB alpha0.1; LinearSVC C0.1,class_weight=balanced,seed42; RF400 pohon,max_depth30,min_samples_leaf2,class_weight=balanced_subsample,seed42. TF-IDF lowercase,ngram1–2,min_df2. Model joblib lama tersedia tetapi tidak dipakai karena membership training670/pseudo1451 berbeda. Semua model tahap ini **RETRAINED_LOCKED_PARAMETERS**, bukan retune. File FINAL_ANALYSIS_LOCKED_PLAN.json dicatat sebelum fitting/evaluasi additional test. Model tambahan balanced/high-confidence/size-matched sudah ditentukan sebelum hasil test dan tidak dipilih untuk deployment berdasarkan hasilnya.

## 2. Human Annotation

{f.table(s['validation'].drop(columns=['mapping']).round(6))}

Pemetaan positive→POSITIF,negative→NEGATIF,e→EXCLUDE dan kapitalisasi exclude disahkan pengguna; nilai mentah dipertahankan. Blank0, invalid setelah pemetaan0; NEEDS_HUMAN_REVIEW untuk input baru kosong. Join memakai audit_id/test_id **dan**comment_id, one-to-one, teks sama dengan KEY. Hash kedua workbook manusia diperiksa tidak berubah setelah analisis. Anotasi baru dipakai audit/evaluasi, bukan training.

## 3. Pseudo-Label Quality Before vs After Filtering

{f.table(rn(s['quality']))}

Audit akhir60/150 tepat=40%,81/150 EXCLUDE=54%,9/150 salah polaritas=6%. Precision pseudoNEG32/100=32%; POS28/50=56%. Conditional precision60/69=86.96% bukan overall accuracy40%. Audit awal conditional49/60=81.67%; per-class conditional awalNEG94.74% danPOS59.09% mengeluarkan EXCLUDE dari denominator, sedangkan overall per-class awalNEG51.43%/POS43.33%.95%Wilson CI dan fixed-stratum bootstrap/design-weighted estimate ada pada pseudolabel_audit_before_after.xlsx. Sampling100/50 berbeda dari proporsi pseudo1232/197, sehingga raw overall sampel tidak diperlakukan sebagai estimasi populasi TikTok.

{f.table(rn(s['quality_tests'][['metric','difference_after_minus_before','p_value','p_Holm']]))}

Perubahan raw overall -9 poin, EXCLUDE+14 poin, polarity error-5 poin; ketiganya tidak melewati family-corrected0.05 pada Fisher eksploratif. Sampel/komposisi berbeda dan video beririsan; tidak ada atribusi kausal filtering. Bukti saat ini tidak mendukung klaim peningkatan correctness keseluruhan, sekalipun conditional precision naik. Tidak signifikan bukan bukti kesetaraan atau bukti filter berhasil.

## 4. Eligibility Filtering

Threshold0.40 tetap dari desain awal; grid manusia838 adalah sensitivity analysis tanpa pemilihan rule baru. TF-IDF/eligibility/helper dipasang di training folds, bukan held-out labels. Pada additional test lengkap:{f.table(rn(s['eligibility_test']))}

OOF development dan external additional evaluation dibedakan. Precision EXCLUDE0.7628 dan recall0.6611 pada additional test bukan alasan mengubah threshold. Prior chart840 tetap disimpan; evidence_final memiliki chart838 setelah pending quarantine.

## 5. Original Final Test

{f.table(definition)}

Original current/locked test100 berisi53 NEGATIF,9 POSITIF,38 EXCLUDE; binary62. Hasil asli tersimpan pada original_vs_additional_test.xlsx, disalin tanpa retraining pada test lama dan tanpa menghapus evaluasi lama. Retired MBG2356→MBG1810 tetap terdokumentasi. Original saved models memakai training berbeda, sehingga perubahan angka antar dua test tidak diatribusikan hanya pada sampling. Tidak dibuat pooled descriptive score.

## 6. Additional Independent Test

Additional300 berisi86 NEGATIF,34 POSITIF,180 EXCLUDE; binary120. Seluruh300 hanya dipakai evaluasi. ID/exact normalized text tidak overlap train,all historical pseudo,original test atau audit150. Kandidat direservasi sebelum pemakaian model baru. Semua11 source videos tetap overlap subset lain; sebut independensi membership komentar, bukan video/populasi. Unknown historical sessions cannot be ruled out beyond recorded artifacts. Near-screen lexical bukan jaminan independensi semantik.

## 7. Model Comparison

{f.table(rn(primary[['model','Accuracy','Balanced Accuracy','Macro Precision','Macro Recall','Macro F1','Precision NEGATIF','Recall NEGATIF','F1 NEGATIF','Precision POSITIF','Recall POSITIF','F1 POSITIF','support']]))}

Pada konfigurasi utama, MacroF1 human-only→human+pseudo:MNB0.5769→0.7215,SVM0.5925→0.6224,RF0.5400→0.5691. Accuracy RF turun0.6750→0.6500 walau MacroF1 naik. Majority accuracy0.7167 tetapi Balanced Accuracy0.5/MacroF10.4175; accuracy tinggi saja tidak membuktikan kemampuan POSITIF. Hasil ini tidak menjadi pemilihan model/aturan baru. Pada seluruh kondisi terkunci, skor MacroF1 tertinggi secara deskriptif adalah{best['model']}={best['Macro F1']:.6f}; ini bukan klaim model terbaik umum dan tidak dipakai deployment selection.

## 8. Confidence Intervals

{f.table(rn(mci[['model','estimate','CI95_low','CI95_high']]))}

Comment bootstrap percentile5000,seed42,common paired indices dipakai untuk Accuracy/Balanced Accuracy/MacroF1 semua model. Tidak menilai signifikansi hanya dari beda mean atau overlap CI terpisah. Unit komentar dianggap exchangeable pada analisis utama; karena11 video overlap, source-video cluster bootstrap dan paired-difference CI juga disediakan. Jumlah cluster kecil membatasi ketepatan dan inferensi populasi. Bootstrap training variability/label uncertainty tidak dicakup karena model dianggap fixed.

## 9. Paired Tests

{f.table(rn(s['mcnemar'][['model_A','model_B','b_A_correct_B_wrong','c_A_wrong_B_correct','statistic_exact_min_b_c','p_value','p_Holm','multiplicity_family']]))}

Exact binomial McNemar dua sisi menguji paired correctness/accuracy, bukan MacroF1 secara langsung. Tiga augmentation contrasts a priori mendapat Holm3. Top-two dari7 primary disesuaikan terhadap21 pasangan, top-two dari16 locked conditions terhadap120 pasangan karena dipilih posthoc. MNB augmentation pHolm0.038818 mendukung beda paired error rate pada asumsi independensi komentar; SVM/RF tidak. Top-two primary pHolm0.055766 dan top-two seluruh kondisi pHolm1 tidak cukup untuk klaim superioritas setelah multiplicity. Cluster sensitivity dan source dependence tetap membatasi generalisasi; exact test menyelesaikan small discordants, bukan dependency video.

## 10. Ablation

{f.table(rn(ab[['scenario','pseudo_count_full_fit','pseudo_NEGATIF','pseudo_POSITIF','OOF_MacroF1_MNB','OOF_MacroF1_SVM','OOF_MacroF1_RF']]))}

A0tanpa pseudo;A1LR seluruh kandidat tanpa filter;A2agreement;A3agreement+minconfidence0.60;A4eligibility0.40+agreement+confidence0.60. Counts tabel dari full-human helper fit; counts tiap fold disimpan terpisah. Seluruh helper/eligibility/TF-IDF dipasang ulang pada training fold dan semua validation ID/teks dikeluarkan dari fitting eligibility. Tidak memakai test lama/additional. Pada CV ini A4 bukan pemenang konsisten: MNB lebih tinggi padaA3,RF padaA1,SVM padaA4. Tidak diklaim kualitas labelA1–A3 diketahui karena tidak diaudit manusia. Hyperparameters dipilih dahulu pada human historis; CV reused-development ini eksploratif, bukan independent nested model-selection estimate.

## 11. Data Quantity vs Label Quality vs Class Imbalance

{f.table(rn(q[['condition','algorithm','total_training_full_fit','training_NEGATIF','training_POSITIF','training_NEG_fraction','confidence_threshold','CV_MacroF1','additional_test_MacroF1']]))}

Human665:76.39%NEG;current1931:84.26%NEG;balanced959:68.30%NEG;high-confidence792:78.03%NEG. Balanced memakai147+147 pseudo, seed42; highconfidence0.80 fixed; size-matched current294 pseudo mempertahankan sampling acak mixture tanpa forced balance. Balanced dan size-matched sama jumlah pseudo sehingga memberi kontrol parsial ukuran, tetapi record berbeda dan kualitas manusia unknown. Conditional confidence bukan verified label quality; highconfidence tidak otomatis unggul. Perbandingan ini memisahkan beberapa faktor secara deskriptif, tidak membuktikan sebab-akibat noise vs imbalance. Additional results hanya evaluasi semua kondisi yang sudah ditetapkan, tidak dipakai memilihnya.

## 12. End-to-End Performance

Threshold0.40 menerima144/300 (coverage48%) dan menolak156/300 (52%).119 EXCLUDE benar ditolak,61 EXCLUDE salah diterima;37 human VALID salah ditolak;83 VALID diterima. Sentiment metrics pada83 accepted-valid dipisahkan dari kesalahan eligibility.

{f.table(rn(conditional[['model','accepted_human_VALID','accepted_valid_Accuracy','accepted_valid_Balanced Accuracy','accepted_valid_Macro F1','end_to_end_correct_count','end_to_end_all_count','end_to_end_accuracy_all','end_to_end_MacroF1_3outcomes']]))}

MNB current end-to-end187/300=62.33%, berbeda dari binary accuracy97/120=80.83%. EXCLUDE di sini adalah reject outcome pipeline, bukan kelas sentimen downstream. Confusion matrices memasukkan semua300; accepted EXCLUDE bukan true binary case dan tetap salah pada evaluasi keseluruhan.

## 13. Error Analysis

error_analysis.xlsx memuat{len(s['errors'])} model-comment errors dari7 konfigurasi utama beserta semua record binary untuk konteks. ID dianonimkan; username mentions,URL,long IDs disamarkan; tidak ada metadata username/userID atau comment_id asli. Kategori overlapping memakai petunjuk sangat pendek,negasi,slang,tawa/ironi,kontras sentiment,konteks video dan ambiguity. Sarkasme/mixed/context adalah coding interpretatif awal yang perlu review manusia, bukan label manusia baru atau penjelasan kausal yang dipastikan. Rincian permodel/perkategori disimpan, tanpa mengarang kategori yang tidak terdeteksi. Sheet terpisah juga memuat98 eligibility errors dan seluruh pipeline errors terhadap300 human labels, sehingga kesalahan eligibility tidak disamakan dengan polaritas.

## 14. Leakage and Dataset Independence

Audit sebelumnya dipertahankan dan copied sebagai evidence. Ada0 exact overlap train/test pada ID maupun normalized text. New audit150 tidak digunakan training dan additional300 tidak digunakan feature/threshold/model selection. Source-video overlap11,near duplicates dan percakapan yang tidak lengkap tetap risiko dependence. development92 seluruhnya overlap training historis; tidak digunakan independent development. Model/helpers pada CV fold-local mencegah direct validation label leakage; fixed params yang dipilih historis dan penggunaan sourcevideos sama masih membatasi estimasi. Hasil old vs additional tidak digabung.

## 15. Limitations

1. Binary additional120 dengan34 POSITIF, bukan seluruh300; uncertainty kelas minoritas tetap ada.
2. Sampel tidak mewakili opini populasi TikTok/Indonesia; video sama dan collection selection bias.
3. Audit class-stratified100/50 dan before/after70/30 tidak directly population-comparable; after1429 audit bukan audit semua training variants1266.
4.2 kelompok konflik normalized text (5 record),11 draft,MBG4918 RAGU_DOSPEM belum disahkan.2 draft IDs memiliki keputusan pada sumber historis lain tetapi tetap ditahan secara konservatif. Tidak dilakukan inferensi AI untuk menyelesaikannya.
5. Error coding otomatis/interpretatif memerlukan konfirmasi manusia khususnya sarcasm/mixed/context. Provenance anotator/tanggal dan repeat annotation tambahan belum dibuktikan oleh pengisian satu kolom.
6. McNemar/ordinary bootstrap mengasumsikan komentar independen; few-video cluster sensitivity tidak menghilangkan seluruh bias. Posthoc pairs mendapat family adjustment tetapi interpretasi tetap eksploratif.
7. Model retrained dengan software lokal dan data lebih bersih berbeda dari model lama; snapshot/params/version dicatat. CI tidak mencakup seluruh pipeline training uncertainty.
8. Kontrol jumlah/komposisi tidak sepenuhnya mengisolasi kualitas label; condition-specific human audits belum tersedia.

## 16. Evidence-Based Conclusions

Pada additional test yang dievaluasi, penambahan pseudo dengan konfigurasi terkunci menghasilkan MacroF1 lebih tinggi pada ketiga algoritma utama, tetapi pola Accuracy dan hasil CV/ablation berbeda. MNB augmentation menunjukkan perbedaan paired correctness pada asumsi komentar independen; ini tidak menetapkan keunggulan umum algoritma atau keberhasilan universal pseudo-labeling. SVM/RF dan perbandingan top-two tidak memberi bukti cukup setelah multiplicity untuk klaim yang lebih luas.

Audit akhir memperlihatkan mayoritas sampel(54%) seharusnya EXCLUDE dan overall correctness40%; conditional precision86.96% tidak boleh dipakai menyembunyikan kegagalan eligibility. Before/after tidak mendukung klaim kausal perbaikan filter. Karena quantity,class balance,selection dan kualitas label berubah bersama, peningkatan model tidak boleh diatribusikan pada satu faktor saja. Coverage48% dan end-to-end62.33% pada MNB current menunjukkan binary score tidak mencerminkan seluruh sistem.

Seluruh hasil harus dibaca bersama CI,source overlap,ukuran kelas positif,dan keputusan manusia pending. Tidak ada paper yang direvisi dan tidak ada rule/model baru dipilih menggunakan additional test. Analisis berhenti pada evidence dan laporan ini.

Metode statistik mengacu pada [SciPy binomtest](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html) dan [SciPy Fisher exact](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html); parameter model berasal dari notebook sumber, bukan rekomendasi internet.
'''
 f.md('FINAL_REVISION_ANALYSIS_REPORT.md',report)
 # Source review status: empirical evidence does not imply requirement scientifically resolved.
 review=[]
 for no,status,detail in [(1,'EVIDENCE_AVAILABLE_WITH_LIMITATIONS','additional300/120 binary; current test preserved; all11 videos overlap'),(2,'EVIDENCE_COMPLETE_FOR_FROZEN1429','audit150,CI,before-after; low overall quality remains; effective1266 variants not separately audited'),(3,'EVIDENCE_AVAILABLE','human-only OOF838,threshold sensitivity,frozen0.40; external E2E evaluation'),(4,'EVIDENCE_AVAILABLE','A0-A4 fold-local pseudo CV; no test-based choices'),(5,'EVIDENCE_AVAILABLE_PARTIAL_IDENTIFICATION','balanced,highconfidence,size-matched; no causal attribution'),(6,'EVIDENCE_AVAILABLE_WITH_DEPENDENCE','exact overlap0; source overlap11 and near review remain'),(7,'EVIDENCE_COMPLETE','historical136 plus all frozen/effective counts and quarantine trail'),(8,'PARTIAL_HUMAN_DOCUMENTATION_NEEDED','pilot reliability/guideline exist; annotator dates/independent second annotation/pending adjudication not supplied'),(9,'EVIDENCE_AVAILABLE_WITH_ASSUMPTIONS','bootstrap5000 comment+cluster; exact McNemar Holm; few11 clusters'),(10,'EVIDENCE_COMPLETE','majority NEGATIF explicitly evaluated'),(11,'EVIDENCE_COMPLETE_FOR_ADDITIONAL_TEST','eligibility+sentiment,coverage,3outcome confusion; no old-test reanalysis'),(12,'SENSITIVITY_COUNTS_AVAILABLE','fixed0.60/0.80 comparison; confidence calibration or audit of every threshold not available'),(13,'DOCUMENTED_LOCKED_PARAMETERS','source saved tuning outputs; actual retrain provenance; no retune'),(14,'PRELIMINARY_CODING_AVAILABLE','anonymized content error analysis; human confirmation of semantic categories outstanding'),(15,'DEFERRED_NO_PAPER_REVISION','introduction not edited'),(16,'METHOD_EVIDENCE_AVAILABLE_PAPER_DEFERRED','notebook/manifests/provenance ready; manuscript unchanged'),(17,'EVIDENCE_VISUALS_AVAILABLE','plots and tables exported, scales0-1'),(18,'NEUTRAL_ANALYSIS_AVAILABLE_PAPER_DEFERRED','report avoids general superiority/causal noise claims'),(19,'LIMITATIONS_DOCUMENTED','11video dependence,nonpopulation sampling,source provenance'),(20,'EVIDENCE_CONCLUSIONS_AVAILABLE_PAPER_DEFERRED','analysis conclusion only; manuscript not edited'),(21,'DEFERRED_JOURNAL_CONFIRMATION','English/template/language editor requirements unverified and paper unchanged'),(22,'DEFERRED_REFERENCE_VERIFICATION','bibliography/DOIs not revised or fully reverified')]:review.append({'review_item':no,'status':status,'evidence_or_remaining_work':detail})
 f.book('FINAL_REVIEW_EVIDENCE_STATUS.xlsx',{'review_items':pd.DataFrame(review)})
 # Summary with both frozen and effective counts, not an overwrite of prior canonical registry.
 counts=pd.DataFrame([{'dataset':'master','n':4706},{'dataset':'historical unique human','n':849},{'dataset':'all confirmed human registry with evaluation-role flags','n':1399},{'dataset':'frozen polarity before pending quarantine','n':667},{'dataset':'effective final polarity','n':len(s['human'])},{'dataset':'effective eligibility','n':len(s['elig'])},{'dataset':'frozen pseudo audited','n':1429},{'dataset':'effective current pseudo generated fixed rules','n':len(s['pseudo'])},{'dataset':'effective current augmented training','n':len(s['human'])+len(s['pseudo'])},{'dataset':'new audit','n':150},{'dataset':'additional all human labels','n':300},{'dataset':'additional binary','n':120}]);counts.to_excel(E/'canonical_counts_frozen_vs_effective.xlsx',index=False)
 # Current phase figures and tables. Prior evidence kept as copies with explicit original names.
 copies=['leakage_audit.xlsx','near_duplicate_review.xlsx','file_inventory.xlsx','canonical_registry.xlsx','human_annotation_validation.xlsx','pseudolabel_audit_before_after.xlsx','pseudolabel_audit_before_after.png','pseudolabel_confusion_matrix.png','additional_test_model_results.xlsx','bootstrap_confidence_intervals.xlsx','mcnemar_results.xlsx','end_to_end_evaluation.xlsx','end_to_end_confusion_matrix.png','ablation_results.xlsx','ablation_macro_f1.png','pseudo_quantity_quality_imbalance_analysis.xlsx','error_analysis.xlsx','original_vs_additional_test.xlsx','PENDING_HUMAN_DECISIONS.xlsx','post_annotation_pseudo_training_reconciliation.xlsx','FINAL_REVIEW_EVIDENCE_STATUS.xlsx','FINAL_REVISION_ANALYSIS_REPORT.md','PSEUDOLABEL_QUALITY_REPORT.md']
 for name in copies:shutil.copy2(OUT/name,E/name)
 shutil.copy2(OUT/'data_flowchart.png',E/'data_flowchart_PRE_HUMAN.png')
 fig,ax=plt.subplots(figsize=(13,9));ax.axis('off');lines=['Master4706 -> prior clean pool3620 -> reserve additional300 -> helper input3320','Human prior667/eligibility840 -> pending IDs held out -> human665/eligibility838','Frozen pseudo1429 -> blind human audit150 (quality40% correct /54% EXCLUDE /6% polarity error)','Hold all audit150 + pending HS -> candidate3169 -> locked helper rules0.40/0.60 -> pseudo1266','Final training: human665 OR augmented1931; balanced959; highconfidence792; size-matched959','Additional human300:86 NEG /34 POS /180 EXCLUDE -> binary120 (EVALUATION ONLY)','Eligibility0.40:accept144 /reject156;83 accepted VALID;61 EXCLUDE wrongly accepted','Bootstrap5000 + paired McNemar + fold-local CV ablation; no new rule selected','STOP: ANALYSIS COMPLETE; paper unchanged; human pending decisions remain']
 for i,line in enumerate(lines):
  y=.95-i*.105;ax.text(.5,y,line,ha='center',va='center',fontsize=10,bbox=dict(boxstyle='round,pad=.55',facecolor='#e8f1fa',edgecolor='#315879'))
  if i<len(lines)-1:ax.annotate('',xy=(.5,y-.075),xytext=(.5,y-.035),arrowprops=dict(arrowstyle='->'))
 fig.tight_layout();fig.savefig(E/'data_flowchart_final.png',dpi=180);plt.close(fig)
 # Quantity comparison uses full y-axis to avoid exaggerating small differences.
 fig,ax=plt.subplots(figsize=(11,5));names=list(f.CONDITIONS);x=np.arange(len(names))
 for i,a in enumerate(['MNB','SVM','RF']):ax.bar(x+(i-1)*.25,[q.loc[q.condition.eq(c)&q.algorithm.eq(a),'additional_test_MacroF1'].iloc[0] for c in names],.25,label=a)
 ax.set_xticks(x,['human','current','balanced','high-conf','size-match']);ax.set(ylim=(0,1),ylabel='Additional test Macro F1',title='All quantity/composition conditions locked before test; no selection');ax.legend();fig.tight_layout();fig.savefig(E/'class_imbalance_comparison.png',dpi=180);plt.close(fig)
 print('Final report16 sections and evidence exported',flush=True)
 return pd.DataFrame(review)

if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');s=f.joblib.load(E/'final_analysis_state.joblib');tables,_,_=f.validate_annotations();s['quality'],s['quality_ci'],s['quality_tests']=f.quality_audit(tables['pseudo_audit']);f.joblib.dump(s,E/'final_analysis_state.joblib');final_eligibility_oof(s['elig']);render(s)
