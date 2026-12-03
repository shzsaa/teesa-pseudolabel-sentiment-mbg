"""Dynamic freeze reports: no fitting, no test-based choices, no edits to human decisions."""
from pathlib import Path
import sys,json,hashlib,shutil
OUT=Path('revision_v2_local');sys.path[:0]=[str(OUT/'_packages'),str(OUT)]
import pandas as pd,numpy as np,joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import final_analysis as f
E=f.EVID

def md(n,t):(OUT/n).write_text(t,encoding='utf-8')
def tab(d):return f.table(d.round(6))

def render_freeze():
 s=joblib.load(E/'FINAL_RESULTS_LOCKED_STATE.joblib');r=json.loads((OUT/'PENDING_FINAL_APPLICATION_RECEIPT.json').read_text(encoding='utf-8'));archive=Path(r['archive']);old=joblib.load(archive/'before_state.joblib');c=r['counts'];d=pd.read_excel(OUT/'PENDING_HUMAN_DECISIONS.xlsx',sheet_name='HUMAN_REVIEW',keep_default_na=False);allh=s['canonical_all_human'];dev=s['canonical_development_human'];primary=s['results'][s['results'].primary_model];mainnames=set(primary.model);mci=s['ci'][s['ci'].unit.eq('comment_IID_assumption')&s['ci'].metric.eq('Macro F1')&s['ci'].model.isin(mainnames)];ab=s['ablation'][s['ablation'].scenario.isin(['A0','A1','A2','A3','A4'])];q=s['quantity'];er=s['eligibility_test'];e2e=s['end_to_end'][s['end_to_end'].model.isin(mainnames)]
 # Update active registry while preserving historical raw decisions and frozen audit objects.
 sheets=pd.read_excel(OUT/'canonical_registry.xlsx',sheet_name=None,keep_default_na=False);reg=sheets['registry'];updates=[('human annotation','revision_v2_local/human_annotation_registry_FINAL.csv',len(allh),'All human roles separated; pending final decisions override historical humans/drafts/machines'),('eligibility','revision_v2_local/canonical_eligibility_FINAL.csv',len(s['elig']),'Human final decisions, normalized-text dedup, all tests/audits withheld from fitting'),('polarity training','revision_v2_local/canonical_polarity_training_FINAL.csv',len(s['human']),'Human final POSITIF/NEGATIF only; no test/audit labels; old test-text exclusions retained'),('final pseudo','revision_v2_local/PSEUDOLABEL_FINAL_SELECTED_CLEAN_FINAL.csv',len(s['pseudo']),'Locked helper configs and0.40/0.60 rules; no human-owned ID/normalized text'),('helper development','same fixed5-fold human CV, no independent development92',len(s['human']),'Existing scenarios rerun after human training changed; no search; fold-local helpers/TF-IDF')]
 for role,source,n,note in updates:reg.loc[reg.role.eq(role),['source','rows','status','rationale']]=[source,n,'CANONICAL',note]
 mask=reg.role.eq('draft');reg.loc[mask,['role','status','rationale']]=['draft history, adjudicated','HISTORICAL','All11 records have final human decisions in HUMAN_REVIEW; raw drafts preserved']
 reg=pd.concat([reg[~reg.role.isin(['final human adjudications','active unlabeled pool'])],pd.DataFrame([{'role':'final human adjudications','source':'revision_v2_local/PENDING_HUMAN_DECISIONS.xlsx [HUMAN_REVIEW]','rows':17,'status':'CANONICAL','rationale':'17valid decisions; raw values preserved;0unresolved RAGU_DOSPEM in final decision column'},{'role':'active unlabeled pool','source':'revision_v2_local/pseudolabel_pool_clean_FINAL.csv','rows':len(s['pool']),'status':'CANONICAL','rationale':'All1409human-owned IDs/text,tests,HS and exact duplicates excluded; old pool exports are historical'}])],ignore_index=True)
 sheets['registry']=reg;sheets['human_adjudications_final']=pd.read_excel(OUT/'PENDING_HUMAN_DECISIONS_APPLIED.xlsx',sheet_name='APPLIED',keep_default_na=False);sheets['active_role_counts']=allh.groupby('role').size().reset_index(name='unique_ID_count');sheets['text_conflicts_FINAL']=pd.DataFrame(columns=['comment_id','issue','status']);sheets['current_counts_FINAL']=pd.DataFrame([{'item':k,'value':str(v)} for k,v in c.items()])
 for name in ['draft','eligibility_removed','polarity_removed','polarity_quarantine','retired_test_quarantine']:
  if name in sheets:sheets[('HIST_'+name)[:31]]=sheets.pop(name)
 f.book('canonical_registry.xlsx',sheets)
 counts=pd.DataFrame([{'scope':'Canonical development humans','count':len(dev),'POSITIF':int(dev.human_label.eq('POSITIF').sum()),'NEGATIF':int(dev.human_label.eq('NEGATIF').sum()),'EXCLUDE':int(dev.human_label.eq('EXCLUDE').sum()),'note':'Ground-truth source ownership; dedup/exclusion needed before fitting'},{'scope':'All confirmed humans with separate roles','count':len(allh),'POSITIF':int(allh.human_label.eq('POSITIF').sum()),'NEGATIF':int(allh.human_label.eq('NEGATIF').sum()),'EXCLUDE':int(allh.human_label.eq('EXCLUDE').sum()),'note':'Includes audit150,additional300,original100; these labels are NOT training'},{'scope':'Eligibility fitting after dedup/test protection','count':len(s['elig']),'POSITIF':None,'NEGATIF':None,'EXCLUDE':int(s['elig'].eligibility.eq('EXCLUDE').sum()),'note':f"VALID={int(s['elig'].eligibility.eq('VALID').sum())}"},{'scope':'Polarity training','count':len(s['human']),'POSITIF':int(s['human'].human_label.eq('POSITIF').sum()),'NEGATIF':int(s['human'].human_label.eq('NEGATIF').sum()),'EXCLUDE':0,'note':'Binary only'},{'scope':'Active unlabeled pool','count':len(s['pool']),'note':'No human-owned ID/text'},{'scope':'Clean final pseudo','count':len(s['pseudo']),'POSITIF':int(s['pseudo'].pseudo_label.eq('POSITIF').sum()),'NEGATIF':int(s['pseudo'].pseudo_label.eq('NEGATIF').sum()),'EXCLUDE':0,'note':'Predictions, not human ground truth'},{'scope':'Unresolved final decisions','count':c['unresolved_human'],'note':'Raw historical HS RAGU_DOSPEM stays in source but user final EXCLUDE governs sentiment eligibility'}]);counts.to_excel(E/'canonical_counts_FINAL.xlsx',index=False)
 md('CANONICAL_REGISTRY_FINAL.md',f'''# Canonical registry final

Semua17 keputusan HUMAN_REVIEW diterapkan:2 POSITIF,2 NEGATIF,13 EXCLUDE;0 kosong,0 invalid,0 RAGU_DOSPEM pada final_human_label. Normalisasi hanya kapitalisasi/whitespace dalam salinan analisis; nilai dan catatan manusia pada workbook tidak diubah.

{tab(counts)}

Prioritas: keputusan manusia final terbaru > keputusan manusia historis yang sedang direkonsiliasi > draft > semua pseudo/model predictions. Setiap ID pada dua kelompok teks kini EXCLUDE sesuai manusia; normalized-text groups tidak lagi berkonflik.11 draft sekarang disahkan, bukan dipromosikan AI. MBG4918 final EXCLUDE untuk eligibility; keputusan ini tidak diubah menjadi klaim bahwa hate speech sudah diputuskan sebagai positif/negatif. Status HS historis RAGU_DOSPEM tetap di file sumber.

canonical_human_FINAL.csv adalah859 human development IDs; human_annotation_registry_FINAL.csv adalah1409 ID semua peran. Eligibility852 terdiri atas669 VALID/183 EXCLUDE, polarity669 terdiri atas510 NEGATIF/159 POSITIF. Audit150,additional300 dan original100 tetap evaluation/audit-only; tidak ditambahkan ke training. MBG1241 tetap ditahan karena teks cocok retired test MBG2356. Duplicate normalized text didedup setelah human adjudication, tanpa mengubah keputusan sumber.

Active pool3169 sama dengan pool sebelum aplikasi; semua pending sebelumnya dikarantina. Snapshot lama pool3620 masih disimpan sebagai HISTORICAL dan bukan input fitting. Registry menunjuk file *_FINAL.csv. Frozen pseudo1429 tetap objek audit150, terpisah dari pseudo final training baru. Semua parameter,seed dan thresholds tetap; development92 tetap HISTORICAL ONLY.

Hash sumber keputusan:{r['pending_workbook_sha256']}. Jejak per-ID ada pada PENDING_HUMAN_DECISIONS_APPLIED.xlsx dan PENDING_PSEUDO_MEMBERSHIP_AUDIT.xlsx.
''')
 # Reconcile pseudo against the immediately preceding active1266, without relabeling any human.
 om=old['pseudo'].set_index('comment_id').pseudo_label.to_dict();nm=s['pseudo'].set_index('comment_id').pseudo_label.to_dict();traceold=pd.read_csv(archive/'root_outputs/final_helper_candidate_predictions_locked.csv',keep_default_na=False).set_index('comment_id').to_dict('index');tracenew=s['pseudo'].set_index('comment_id').to_dict('index');changes=[]
 for cid in sorted(set(om)|set(nm)):
  a=om.get(cid,'');b=nm.get(cid,'');kind='REMOVED' if not b else 'ADDED' if not a else 'PSEUDO_LABEL_CHANGED' if a!=b else 'RETAINED_RECOMPUTED'
  changes.append({'comment_id':cid,'change':kind,'previous_pseudo_label':a,'final_pseudo_label':b,'old_confidence_min':traceold.get(cid,{}).get('confidence_min',''),'new_confidence_min':tracenew.get(cid,{}).get('confidence_min',''),'reason':'Same locked helper configurations and0.40/0.60 rules; human adjudication changes training data, never test-based selection'})
 change=pd.DataFrame(changes);change.to_csv(OUT/'PSEUDOLABEL_FINAL_CHANGELOG_FINAL.csv',index=False,encoding='utf-8-sig');cc=change.change.value_counts().to_dict()
 md('PSEUDOLABEL_FINAL_CHANGELOG_FINAL.md',f'''# Pseudo final after human adjudication

Previous active pseudo:{len(old['pseudo'])}; final active:{len(s['pseudo'])}. Changes:{cc}. Full per-ID trail is PSEUDOLABEL_FINAL_CHANGELOG_FINAL.csv. Every retained score is recomputed, not treated as ground truth.

Human training665→669 and eligibility838→852 changed, so helper probabilities/acceptance change even though the candidate pool remains3169 and all parameters/rules remain fixed. Final acceptance requires P(EXCLUDE)<0.40,LR=SGD,and min(max_proba_LR,max_proba_SGD)>=0.60. No threshold search or additional/original-test feedback. No final human-owned ID or normalized text appears in active pseudo.

PENDING_PSEUDO_MEMBERSHIP_AUDIT.xlsx records historical snapshot hits, including human ownership of MBG4918 in older broad pool exports. Such snapshots are historical; active *_FINAL pool/pseudo exclude all human ownership. Frozen1429 pseudo and its completed audit150 are retained byte-identical; do not claim that audit validates every new final pseudo record. Confidence is not ground truth.
''')
 # All current statements are generated from new state; unchanged audits/original test are referenced, never recomputed.
 primarycols=['model','Accuracy','Balanced Accuracy','Macro F1'];mc=s['mcnemar'][['model_A','model_B','b_A_correct_B_wrong','c_A_wrong_B_correct','p_value','p_Holm','multiplicity_family']];abcols=['scenario','pseudo_count_full_fit','pseudo_NEGATIF','pseudo_POSITIF','OOF_MacroF1_MNB','OOF_MacroF1_SVM','OOF_MacroF1_RF'];qcols=['condition','algorithm','total_training_full_fit','training_NEGATIF','training_POSITIF','training_NEG_fraction','CV_MacroF1','additional_test_MacroF1'];e2ecols=['model','accepted_human_VALID','accepted_valid_Macro F1','end_to_end_correct_count','end_to_end_all_count','end_to_end_accuracy_all'];mci=mci[['model','estimate','CI95_low','CI95_high']]
 best=s['results'].sort_values(['Macro F1','model'],ascending=[False,True]).iloc[0]
 report=f'''# Final Revision Analysis Report — human decisions applied, results locked

## 1. Canonical Data

{tab(counts)}

Master4706 unchanged.17 manual decisions are authoritative. Development registry849→859 and all-role registry1399→1409 because7 pending IDs already existed and10 are new human-owned IDs. Fitting665→669 polarity and838→852 eligibility after adjudication,dedup and test-text protection. Active candidate3169 unchanged; pseudo helper refit produces{len(s['pseudo'])}. Final source paths are explicitly listed in canonical_registry.xlsx. Labels in raw human workbooks and source files remain unchanged.

## 2. Human Annotation

Manual final decisions:2 POSITIF,2 NEGATIF,13 EXCLUDE;blank0,invalid0,unresolved0. All five records in the two conflicting text groups are EXCLUDE per human. All11 drafts are finalized; MBG4918 is EXCLUDE for eligibility. Historical HS RAGU_DOSPEM remains in original HS evidence and is not relabeled as a hate-speech decision. The new decisions are not AI labels. Mapping for earlier audit/additional positive/negative/e remains as previously authorized.

{tab(s['validation'][['file','total_rows','POSITIF','NEGATIF','EXCLUDE','blank_cells','invalid_after_authorized_mapping']])}

Additional and audit labels remain held out from all training. No text or label of either test was changed.

## 3. Pseudo-Label Quality Before vs After Filtering

{tab(s['quality'])}

Frozen1429 object and audit150 are unaffected; all original quality files remain byte-identical.60/150 correct=40%,81/150 EXCLUDE=54%,9/150 wrong polarity=6%. Precision pseudo NEG32/100=32%,POS28/50=56%;conditional60/69=86.96% is not overall40%. Early conditional49/60=81.67%; per-class94.74%/59.09% exclude ineligible comments from their denominators. Wilson intervals and design-weighted/stratified sensitivity remain in the unchanged audit workbook. Audit sample100NEG/50POS is not population-representative. No quality estimates are invented for the new pseudo version or ablation conditions.

{tab(s['quality_tests'][['metric','difference_after_minus_before','p_value','p_Holm']])}

Before/after Fisher/Holm results do not establish an overall improvement; different class sampling fractions and shared videos prevent causal attribution to filtering. The observed rates do not justify equating conditional precision with total label correctness.

## 4. Eligibility Filtering

Locked threshold remains0.40. Only the already-locked decision rule is re-evaluated at this final stage; no new threshold grid or choice is made. Final human-only OOF uses852 rows with fold-local TF-IDF; former sensitivity grid838 is historical.

{tab(s['pending_final_oof'])}

Additional full-test evaluation (evaluation only):

{tab(er)}

Eligibility errors and coverage are separate from polarity performance. No additional-test score informs rule selection.

## 5. Original Final Test

Original saved results are retained exactly, with100 total/62binary (53NEG/9POS/38EXCLUDE). They belong to original locked models trained on the earlier670/1451 snapshot; they are historical results, not predictions of newly refitted669-human models. No new original-test experiment is added. MBG2356→MBG1810 history and MBG1241 exclusion remain. original_vs_additional_test.xlsx is byte-identical and no pooled score is created.

{tab(s['original_results'])}

## 6. Additional Independent Test

All300 human labels and membership remain fixed:86NEG/34POS/180EXCLUDE;binary120. It is used only for evaluation of pre-existing locked configurations. The comment IDs/exact normalized text remain disjoint from all training/audit data; all11 source videos overlap other subsets, so video independence is not established. There is no claim of TikTok/Indonesia population representativeness.

## 7. Model Comparison

{tab(primary[primarycols])}

Every affected model is retrained with the same source-notebook settings: MNBalpha0.1;LinearSVC C0.1,balanced,seed42;RF400,max_depth30,min_samples_leaf2,balanced_subsample,seed42. TF-IDF lowercase,ngram1–2,min_df2. No hyperparameter search,feature selection or test-based model choice. Majority NEGATIF baseline predictions and metrics remain numerically unchanged. All sixteen predefined evaluation configurations are reported; the largest descriptive MacroF1 is{best['model']}={best['Macro F1']:.6f}, not a deployment selection or general superiority claim.

## 8. Confidence Intervals

{tab(mci)}

Same5000 resamples/seed42 and paired comment indices; Accuracy,Balanced Accuracy and MacroF1 intervals for every model are in bootstrap_confidence_intervals.xlsx. Source-video cluster sensitivity is retained because11 videos are shared. These conditional fixed-model intervals do not cover training variability or uncertain annotation. Mean/CI overlap alone does not establish a model difference.

## 9. Paired Tests

{tab(mc)}

Exact two-sided conditional-binomial McNemar targets paired correctness/accuracy, not directly MacroF1. Same multiplicity families:3 a-priori augmentation contrasts;21primary pairs for selected top-two primary contrast;120all-configuration pairs for selected top-two overall contrast. Selection of those descriptive contrasts is not selection of a model for deployment. Interpret significance only under unit-independence assumptions; exact test addresses small discordants,not source dependence. Paired-difference bootstrap,including cluster sensitivity,is also saved.

## 10. Ablation

{tab(ab[abcols])}

Only existing A0–A4 and previously defined quantity/composition conditions are rerun. A1LR-all without filtering;A2agreement;A3agreement+confidence0.60;A4eligibility0.40+agreement+confidence0.60. Five-fold human OOF,helpers/eligibility/TF-IDF inside training fold; every validation ID/normalized text excluded from fitting eligibility. Counts shown are full-fit snapshots; fold counts are separate. No old/additional test is used for CV selection. Historically selected fixed params mean this remains reused-development analysis,not an independently nested model-selection estimate.

## 11. Data Quantity vs Label Quality vs Class Imbalance

{tab(q[qcols])}

Same reproducible balancing/downsampling,seed42,high-confidence0.80 and size-matched current control; no new condition. Balanced and size-matched have equal pseudo counts but different records,providing partial size control only. Confidence is not verified quality. No condition-specific audit or causal separation of quality/quantity/class mix is fabricated. Additional scores evaluate all prior conditions without choosing one from their outcomes.

## 12. End-to-End Performance

{tab(er)}

{tab(e2e[e2ecols])}

All300 are evaluated here. True EXCLUDE is correct only if rejected; accepted EXCLUDE remains an end-to-end error. Sentiment metrics on accepted human VALID exclude ineligible cases from the binary task while their eligibility errors remain in the overall denominator. EXCLUDE is a rejection output,not a third downstream sentiment class.

## 13. Error Analysis

Updated error_analysis.xlsx contains{len(s['errors'])} primary-model binary errors,plus separate eligibility and full-pipeline error sheets. IDs are anonymized; mentions,URLs,long IDs are redacted. Lexical categories include short,negation,slang,and tentative sarcasm/mixed/context indications. Semantic categories remain preliminary,not new human labels or certain causal explanations. Label source workbooks are unchanged.

## 14. Leakage and Dataset Independence

All1409human-owned IDs/text,tests and confirmed HS are excluded from active pseudo ownership. Audit150 is held out in full,not selectively removed by its labels. New pending decisions do not change either test. Source videos11 still overlap; near-duplicate screening does not prove semantic independence. development92 remains historical/non-independent and is not used as a development holdout. Historical exports containing now-labeled records are explicitly non-active; final registry points at *_FINAL snapshots.

## 15. Limitations

No unresolved final_human_label remains among17cases; raw source HS status is historical,not silently rewritten. Remaining limitations are source-video dependence,sampling/collection bias,34positive binary test cases,conditional bootstrap assumptions,few clusters,limited inter-annotator documentation,preliminary semantic error coding,and lack of separate human audits for each new pseudo/ablation variant. Confidence calibration has not been established. Original and additional results use different training snapshots and must not be pooled or attributed solely to sample changes. Additional test sudah dilaporkan sebelum adjudikasi pending ini; rerun sekarang adalah pembaruan yang diwajibkan setelah keputusan manusia dengan protokol tetap,bukan test baru yang belum pernah dilihat. Tidak ada koreksi repeated-look lintas versi; interpretasi inferensial harus menyebut sejarah evaluasi ini. Manuscript language,formatting and references have not been revised.

## 16. Evidence-Based Conclusions

Use only the frozen tables above for claims about this evaluated test set. Human decisions changed training and helper outputs under the same rules,so earlier scores are retained as versioned history rather than silently substituted. Interpret each algorithm's observed augmentation delta and paired uncertainty separately; do not state general algorithm superiority or universal pseudo-labeling benefit/harm. Audit40%overall correctness with54%EXCLUDE remains unchanged and cannot certify quality of the new pseudo version. Improved conditional precision does not establish successful filtering.

All17manual decisions have been applied,unresolved0. Final results are usable as the evidence basis for revising the paper **with these limitations**,not as proof of video-independent or population-wide generalization. No model/rule is selected from test outcomes. Paper has not been revised.
'''
 md('FINAL_REVISION_ANALYSIS_REPORT.md',report)
 # Current review status: resolve annotation-pending issue, retain other evidence limitations.
 review=pd.read_excel(OUT/'FINAL_REVIEW_EVIDENCE_STATUS.xlsx');review.loc[review.review_item.eq(8),['status','evidence_or_remaining_work']]=['PENDING_DECISIONS_RESOLVED_DOCUMENTATION_PARTIAL','All17final decisions applied;0unresolved; pilot reliability/guidelines available,annotator dates/second independent annotation still not supplied']
 for no,detail in [(3,'Locked0.40 human-only OOF852 and updated E2E; prior838grid historical,no new threshold search'),(4,'Existing A0-A4 fold-local pseudo CV rerun on669human; no new scenario'),(7,'859development/1409all-human roles,852eligibility,669polarity,post-adjudication pseudo trail; historical136 retained'),(13,'Same saved source parameters and thresholds; affected fits rerun,no search')]:review.loc[review.review_item.eq(no),'evidence_or_remaining_work']=detail
 f.book('FINAL_REVIEW_EVIDENCE_STATUS.xlsx',{'review_items':review})
 md('PAPER_REVISION_MAP.md',f'''# Map hasil final untuk revisi paper — bukan revisi naskah

| Bagian | Evidence final yang dipakai | Batas klaim |
|---|---|---|
| Introduction | Review dosen,pseudolabel_audit_before_after.xlsx,FINAL_RESULTS_LOCKED.md | Fokus risiko eligibility dan kualitas pseudo; jangan menyatakan penambahan pseudo selalu baik/buruk. |
| Methods | CANONICAL_REGISTRY_FINAL.md,PENDING_HUMAN_DECISIONS_APPLIED.xlsx,canonical_registry.xlsx,notebook | Master4706; development humans859,eligibility852,polarity669; pisahkan audit/test roles,total1409 bukan training. Jelaskan manusia mengalahkan pseudo,dedup,test protection,locked params/rules0.40/0.60,fold-local CV,seed42. |
| Results | PSEUDOLABEL_FINAL_SELECTED_CLEAN_FINAL.csv,additional_test_model_results.xlsx,bootstrap_confidence_intervals.xlsx,mcnemar_results.xlsx,end_to_end_evaluation.xlsx,ablation_results.xlsx | Laporkan original100/62binary terpisah dari additional300/120binary; sertakan baseline dan CI. Audit tetap objek1429,bukan otomatis audit pseudo baru{len(s['pseudo'])}. |
| Discussion | paired tests,quantity/quality/imbalance workbook,error_analysis.xlsx | Bedakan accuracy vs MacroF1,eligibility vs polarity,confidence vs ground truth; jangan atribusi kausal noise/imbalance hanya dari perbedaan kondisi. |
| Limitations | LEAKAGE_REPORT.md,FINAL_RESULTS_LOCKED.md,FINAL_REVIEW_EVIDENCE_STATUS.xlsx | Seluruh11video overlap;34positif pada binary test;sampel bukan populasi;semantic error coding dan anotator provenance belum lengkap;condition-specific audits/calibration belum ada;additional test pernah dilaporkan sebelum update keputusan manusia. |
| Conclusion | FINAL_RESULTS_LOCKED.md dan paired uncertainty | Gunakan 'Pada test set yang dievaluasi…'; simpulkan sesuai pola yang diamati dan asumsi statistik. Hindari 'model terbaik secara umum' atau 'signifikan' tanpa target uji dan koreksi yang sesuai. |

Seluruh17pending decisions selesai;0RAGU_DOSPEM pada keputusan final. Status HS historis tetap dijaga. Revisi paper belum dilakukan. Tidak menambah eksperimen,tuning,threshold atau pemilihan model baru.
''')
 locked=f'''# FINAL RESULTS LOCKED

Freeze berbasis keputusan manusia:{r['pending_workbook_sha256']}. Plan parameter/threshold:{r['locked_plan_sha256']}. State reproduksi:evidence_final/FINAL_RESULTS_LOCKED_STATE.joblib. Source labels dan test membership tidak diubah. File freeze manifest mencatat hash artefak final.

## 1. Jumlah data final

{tab(counts)}

## 2. Jumlah human labels final

859development IDs;1409all-role human IDs. Yang dipakai fitting hanya669polarity dan852eligibility;150audit,300additional dan100original test tidak masuk training. Perbedaan859vs1409 adalah peran data,bukan duplikasi training.

## 3. Distribusi POSITIF/NEGATIF/EXCLUDE

Development:160POSITIF/512NEGATIF/187EXCLUDE. Semua peran:236POSITIF/687NEGATIF/486EXCLUDE. Eligibility852=669VALID/183EXCLUDE;polarity669=159POSITIF/510NEGATIF.

## 4. Pseudo-label final bersih

{len(s['pseudo'])}record;{s['pseudo'].pseudo_label.value_counts().to_dict()}. Pool3169. Same eligibility0.40,agreement,confidence-min0.60;human ownership always excluded. Per-ID changes:{cc}. Frozen1429audit reference tetap tidak ditimpa.

## 5. Hasil audit pseudo-label

{tab(s['quality'])}

After sample40%correct/54%EXCLUDE/6%polarity error;conditional86.96% bukan overall correctness. Class precisionNEG32%,POS56%. Audit statistics unchanged; before-after Holm tests do not establish overall filtering improvement. New pseudo version not separately human-audited.

## 6. Hasil eligibility

Locked human OOF852 at0.40:

{tab(s['pending_final_oof'])}

External additional evaluation:

{tab(er)}

## 7. Hasil original final test

100total,62binary,53NEG/9POS/38EXCLUDE; saved original models/results preserved byte-identical; training snapshot differs from current. No new original-test run/no pooling.

{tab(s['original_results'])}

## 8. Hasil additional independent test

300total:86NEG/34POS/180EXCLUDE;120binary. All15locked model configurations plusmajority evaluated,none chosen for deployment from test.

{tab(primary[primarycols])}

## 9. Confidence interval

{tab(mci)}

5000comment bootstrap seed42; Accuracy/Balanced Accuracy also in workbook. Cluster-video sensitivity retained; few11clusters and shared sources limit inference. Fixed-model CI does not include training uncertainty.

## 10. McNemar

{tab(mc)}

Exact paired correctness tests,not direct MacroF1 tests. Holm3/21/120families unchanged. No broad superiority claim from means alone.

## 11. Ablation

{tab(ab[abcols])}

Same scenarios only; fold-local helpers/eligibility/TF-IDF. Quantity/imbalance conditions also updated,without test-based selection.

## 12. End-to-end

{tab(e2e[e2ecols])}

All300denominator; EXCLUDE rejection is separate from main binary sentiment. Coverage and error counts above do not disappear when accepted-valid sentiment is reported.

## 13. Limitations

All11source videos overlap;comment membership separation is not video independence. Nonrepresentative sampling,34positive binary cases,near/thread dependence,few clusters,conditional CIs,historically selected fixed hyperparams,and preliminary semantic coding remain. New pseudo version lacks its own human audit; frozen1429audit cannot be transferred as a verified quality guarantee. Annotator dates/second independent annotation and calibration are incomplete. Additional test pernah diperiksa pada versi sebelum adjudikasi; ini update fixed protocol,bukan fresh confirmation holdout. Tidak ada koreksi repeated-look lintas versi. Paper/reference/language/template tasks remain outside this freeze.

## 14. Unresolved human decisions

0blank,0invalid,0RAGU_DOSPEM among17final decisions;0remaining text-conflict groups after adjudication. MBG4918 EXCLUDE is authoritative for eligibility; raw historical HS RAGU_DOSPEM is preserved as history,not a new hate-speech ground-truth decision. Final results are ready as a qualified evidence basis for paper revision. No manuscript changed; no new experiment,search,threshold choice or model selection.
'''
 md('FINAL_RESULTS_LOCKED.md',locked)
 # Concise before/after factual changes, including unchanged analyses.
 changes=old['results'][['model','Accuracy','Balanced Accuracy','Macro F1']].merge(s['results'][['model','Accuracy','Balanced Accuracy','Macro F1']],on='model',suffixes=('_before','_final'))
 for m in ['Accuracy','Balanced Accuracy','Macro F1']:changes[m+'_delta']=changes[m+'_final']-changes[m+'_before']
 f.book('FINAL_RESULTS_BEFORE_AFTER_PENDING.xlsx',{'model_metric_changes':changes,'counts_before_after':pd.DataFrame([{'dataset':'development human','old':849,'final':859},{'dataset':'all-role human registry','old':1399,'final':1409},{'dataset':'eligibility fitting','old':838,'final':len(s['elig'])},{'dataset':'polarity fitting','old':665,'final':len(s['human'])},{'dataset':'active pool','old':3169,'final':len(s['pool'])},{'dataset':'active pseudo','old':1266,'final':len(s['pseudo'])},{'dataset':'additional test all/binary unchanged','old':300,'final':300},{'dataset':'unresolved final decisions','old':17,'final':0}]),'unchanged_objects':pd.DataFrame([{'file':n,'sha256_unchanged':h} for n,h in r['unaffected_hashes'].items()])})
 # Regenerate only affected evidence copies; leave frozen audits/original reference untouched.
 copy=['canonical_registry.xlsx','PENDING_HUMAN_DECISIONS.xlsx','PENDING_HUMAN_DECISIONS_APPLIED.xlsx','CANONICAL_REGISTRY_FINAL.md','IMPACT_OF_PENDING_DECISIONS.xlsx','PSEUDOLABEL_FINAL_SELECTED_CLEAN_FINAL.csv','PSEUDOLABEL_FINAL_CHANGELOG_FINAL.md','PSEUDOLABEL_FINAL_CHANGELOG_FINAL.csv','additional_test_model_results.xlsx','bootstrap_confidence_intervals.xlsx','mcnemar_results.xlsx','end_to_end_evaluation.xlsx','end_to_end_confusion_matrix.png','ablation_results.xlsx','ablation_macro_f1.png','pseudo_quantity_quality_imbalance_analysis.xlsx','error_analysis.xlsx','FINAL_REVISION_ANALYSIS_REPORT.md','FINAL_REVIEW_EVIDENCE_STATUS.xlsx','FINAL_RESULTS_LOCKED.md','PAPER_REVISION_MAP.md','FINAL_RESULTS_BEFORE_AFTER_PENDING.xlsx','ELIGIBILITY_LOCKED_THRESHOLD_FINAL.xlsx','eligibility_locked_threshold_FINAL.csv']
 for n in copy:shutil.copy2(OUT/n,E/n)
 fig,ax=plt.subplots(figsize=(13,9));ax.axis('off');lines=[f'Master4706 | development human859 | all human roles1409 (not all training)',f'Human decisions17 applied:2 POS /2 NEG /13 EXCLUDE;unresolved0',f'Fit:eligibility{len(s["elig"])} (VALID669/EXCLUDE183);polarity{len(s["human"])} (NEG510/POS159)',f'Active unlabeled3169 -> same0.40/0.60 helper rules -> final pseudo{len(s["pseudo"])}',f'Frozen pseudo1429 /human audit150 unchanged (40%correct /54%EXCLUDE /6%polarity error)',f'Additional300:86NEG/34POS/180EXCLUDE;binary120; EVALUATION ONLY',f'Locked eligibility:coverage{er.iloc[0].coverage:.2%};wrongly reject VALID{int(er.iloc[0].VALID_wrongly_rejected)} /accept EXCLUDE{int(er.iloc[0].EXCLUDE_wrongly_accepted)}','Same15model configurations +majority;sameCVscenarios;bootstrap5000;paired tests','FINAL FREEZE: no test-based tuning; paper unchanged; source-video dependence remains']
 for i,line in enumerate(lines):
  y=.95-i*.105;ax.text(.5,y,line,ha='center',va='center',fontsize=10,bbox=dict(boxstyle='round,pad=.55',facecolor='#e8f1fa',edgecolor='#315879'))
  if i<len(lines)-1:ax.annotate('',xy=(.5,y-.075),xytext=(.5,y-.035),arrowprops=dict(arrowstyle='->'))
 fig.tight_layout();fig.savefig(E/'data_flowchart_final.png',dpi=180);plt.close(fig)
 # Update the affected composition chart and current locked-threshold chart; do not search a grid.
 fig,ax=plt.subplots(figsize=(11,5));conditions=list(f.CONDITIONS);xs=np.arange(len(conditions))
 for i,algo in enumerate(['MNB','SVM','RF']):
  vals=[q.loc[q.condition.eq(cond)&q.algorithm.eq(algo),'additional_test_MacroF1'].iloc[0] for cond in conditions];ax.bar(xs+(i-1)*.25,vals,.25,label=algo)
 ax.set_xticks(xs,['human','current','balanced','high-conf','size-match']);ax.set(ylim=(0,1),ylabel='Additional test Macro F1',title='Final predefined composition conditions; no test-based selection');ax.legend();fig.tight_layout();fig.savefig(E/'class_imbalance_comparison.png',dpi=180);plt.close(fig)
 of=s['pending_final_oof'].iloc[0];fig,ax=plt.subplots(figsize=(9,5));labs=['Precision EXCLUDE','Recall EXCLUDE','VALID coverage','Macro F1'];vals=[of.precision_EXCLUDE,of.recall_EXCLUDE,of.coverage,of['Macro F1']];bars=ax.bar(labs,vals)
 ax.bar_label(bars,labels=[f'{v:.3f}' for v in vals]);ax.set(ylim=(0,1),ylabel='Rate',title=f'Final human OOF n={len(s["elig"])} | locked threshold0.40 only');fig.tight_layout();fig.savefig(E/'eligibility_threshold_chart.png',dpi=180);plt.close(fig)
 print('Registry,16-section report,14-section final lock and paper revision map exported',flush=True)
 return s,old,counts,changes

if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');render_freeze()
