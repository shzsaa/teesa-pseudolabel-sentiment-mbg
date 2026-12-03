# FINAL RESULTS LOCKED

Freeze berbasis keputusan manusia:4da54b289d317976fb70d6529eaa04de555d0d315db11066c6d1de904ea51c95. Plan parameter/threshold:edc9632891646f187b7fbca80a23a423b038c9b9a799843abac43800d951a4da. State reproduksi:evidence_final/FINAL_RESULTS_LOCKED_STATE.joblib. Source labels dan test membership tidak diubah. File freeze manifest mencatat hash artefak final.

## 1. Jumlah data final

| scope | count | POSITIF | NEGATIF | EXCLUDE | note |
| --- | --- | --- | --- | --- | --- |
| Canonical development humans | 859 | 160.0 | 512.0 | 187.0 | Ground-truth source ownership; dedup/exclusion needed before fitting |
| All confirmed humans with separate roles | 1409 | 236.0 | 687.0 | 486.0 | Includes audit150,additional300,original100; these labels are NOT training |
| Eligibility fitting after dedup/test protection | 852 | nan | nan | 183.0 | VALID=669 |
| Polarity training | 669 | 159.0 | 510.0 | 0.0 | Binary only |
| Active unlabeled pool | 3169 | nan | nan | nan | No human-owned ID/text |
| Clean final pseudo | 1266 | 154.0 | 1112.0 | 0.0 | Predictions, not human ground truth |
| Unresolved final decisions | 0 | nan | nan | nan | Raw historical HS RAGU_DOSPEM stays in source but user final EXCLUDE governs sentiment eligibility |

## 2. Jumlah human labels final

859development IDs;1409all-role human IDs. Yang dipakai fitting hanya669polarity dan852eligibility;150audit,300additional dan100original test tidak masuk training. Perbedaan859vs1409 adalah peran data,bukan duplikasi training.

## 3. Distribusi POSITIF/NEGATIF/EXCLUDE

Development:160POSITIF/512NEGATIF/187EXCLUDE. Semua peran:236POSITIF/687NEGATIF/486EXCLUDE. Eligibility852=669VALID/183EXCLUDE;polarity669=159POSITIF/510NEGATIF.

## 4. Pseudo-label final bersih

1266record;{'NEGATIF': 1112, 'POSITIF': 154}. Pool3169. Same eligibility0.40,agreement,confidence-min0.60;human ownership always excluded. Per-ID changes:{'RETAINED_RECOMPUTED': 1217, 'ADDED': 49, 'REMOVED': 49}. Frozen1429audit reference tetap tidak ditimpa.

## 5. Hasil audit pseudo-label

| stage | n | correct | exact_agreement | EXCLUDE_count | EXCLUDE_rate | polarity_error_count | polarity_error_rate | human_VALID | conditional_polarity_precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BEFORE_eligibility | 100 | 49 | 0.49 | 40 | 0.4 | 11 | 0.11 | 60 | 0.816667 |
| AFTER_eligibility | 150 | 60 | 0.4 | 81 | 0.54 | 9 | 0.06 | 69 | 0.869565 |

After sample40%correct/54%EXCLUDE/6%polarity error;conditional86.96% bukan overall correctness. Class precisionNEG32%,POS56%. Audit statistics unchanged; before-after Holm tests do not establish overall filtering improvement. New pseudo version not separately human-audited.

## 6. Hasil eligibility

Locked human OOF852 at0.40:

| threshold_locked | n | Accuracy | Balanced Accuracy | Macro F1 | precision_EXCLUDE | recall_EXCLUDE | F1_EXCLUDE | precision_VALID | recall_VALID | F1_VALID | VALID_wrongly_rejected | EXCLUDE_wrongly_accepted | coverage | rule_selection |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.4 | 852 | 0.638498 | 0.660639 | 0.591863 | 0.335958 | 0.699454 | 0.453901 | 0.883227 | 0.621824 | 0.729825 | 253 | 55 | 0.552817 | NONE; locked threshold only; no search |

External additional evaluation:

| threshold_frozen | n_all | precision_EXCLUDE | recall_EXCLUDE | F1_EXCLUDE | precision_VALID | recall_VALID | F1_VALID | coverage | rejection_rate | VALID_wrongly_rejected | EXCLUDE_wrongly_accepted | accepted_human_VALID | accepted_all |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.4 | 300 | 0.767742 | 0.661111 | 0.710448 | 0.57931 | 0.7 | 0.633962 | 0.483333 | 0.516667 | 36 | 61 | 84 | 145 |

## 7. Hasil original final test

100total,62binary,53NEG/9POS/38EXCLUDE; saved original models/results preserved byte-identical; training snapshot differs from current. No new original-test run/no pooling.

| Model | Accuracy | Balanced_Accuracy | Macro_F1 | Weighted_F1 | Precision_NEGATIF | Recall_NEGATIF | F1_NEGATIF | Precision_POSITIF | Recall_POSITIF | F1_POSITIF | NEG_Benar | NEG_ke_POS | POS_ke_NEG | POS_Benar |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NB_HUMAN | 0.9194 | 0.7222 | 0.7852 | 0.9057 | 0.9138 | 1.0 | 0.955 | 1.0 | 0.4444 | 0.6154 | 53 | 0 | 5 | 4 |
| NB_HUMAN_PSEUDO | 0.9032 | 0.7128 | 0.7584 | 0.8912 | 0.9123 | 0.9811 | 0.9455 | 0.8 | 0.4444 | 0.5714 | 52 | 1 | 5 | 4 |
| SVM_HUMAN | 0.8548 | 0.7767 | 0.742 | 0.8631 | 0.94 | 0.8868 | 0.9126 | 0.5 | 0.6667 | 0.5714 | 47 | 6 | 3 | 6 |
| SVM_HUMAN_PSEUDO | 0.8387 | 0.7212 | 0.7019 | 0.8452 | 0.9216 | 0.8868 | 0.9038 | 0.4545 | 0.5556 | 0.5 | 47 | 6 | 4 | 5 |
| RF_HUMAN | 0.9032 | 0.7128 | 0.7584 | 0.8912 | 0.9123 | 0.9811 | 0.9455 | 0.8 | 0.4444 | 0.5714 | 52 | 1 | 5 | 4 |
| RF_HUMAN_PSEUDO | 0.8871 | 0.7495 | 0.7614 | 0.8843 | 0.9259 | 0.9434 | 0.9346 | 0.625 | 0.5556 | 0.5882 | 50 | 3 | 4 | 5 |

## 8. Hasil additional independent test

300total:86NEG/34POS/180EXCLUDE;120binary. All15locked model configurations plusmajority evaluated,none chosen for deployment from test.

| model | Accuracy | Balanced Accuracy | Macro F1 |
| --- | --- | --- | --- |
| Majority_NEGATIF | 0.716667 | 0.5 | 0.417476 |
| MNB_human_only | 0.716667 | 0.562244 | 0.557292 |
| SVM_human_only | 0.641667 | 0.607729 | 0.594308 |
| RF_human_only | 0.708333 | 0.574213 | 0.576228 |
| MNB_human_pseudo_current | 0.816667 | 0.712038 | 0.737157 |
| SVM_human_pseudo_current | 0.666667 | 0.660739 | 0.6337 |
| RF_human_pseudo_current | 0.641667 | 0.563269 | 0.562675 |

## 9. Confidence interval

| model | estimate | CI95_low | CI95_high |
| --- | --- | --- | --- |
| MNB_human_only | 0.557292 | 0.46 | 0.65812 |
| SVM_human_only | 0.594308 | 0.499358 | 0.68254 |
| RF_human_only | 0.576228 | 0.475859 | 0.673913 |
| MNB_human_pseudo_current | 0.737157 | 0.634398 | 0.827112 |
| SVM_human_pseudo_current | 0.6337 | 0.541716 | 0.720532 |
| RF_human_pseudo_current | 0.562675 | 0.466667 | 0.651763 |
| Majority_NEGATIF | 0.417476 | 0.387755 | 0.444444 |

5000comment bootstrap seed42; Accuracy/Balanced Accuracy also in workbook. Cluster-video sensitivity retained; few11clusters and shared sources limit inference. Fixed-model CI does not include training uncertainty.

## 10. McNemar

| model_A | model_B | b_A_correct_B_wrong | c_A_wrong_B_correct | p_value | p_Holm | multiplicity_family |
| --- | --- | --- | --- | --- | --- | --- |
| MNB_human_only | MNB_human_pseudo_current | 2 | 14 | 0.004181 | 0.012543 | 3 a priori within-algorithm contrasts |
| SVM_human_only | SVM_human_pseudo_current | 6 | 9 | 0.607239 | 0.607239 | 3 a priori within-algorithm contrasts |
| RF_human_only | RF_human_pseudo_current | 15 | 7 | 0.133801 | 0.267601 | 3 a priori within-algorithm contrasts |
| MNB_human_pseudo_current | SVM_human_pseudo_current | 26 | 8 | 0.002935 | 0.055766 | all21 primary model pairs for posthoc selected top-two contrast |
| MNB_human_pseudo_current | MNB_human_pseudo_balanced | 10 | 4 | 0.179565 | 1.0 | all120 pairs across16 locked conditions, posthoc |

Exact paired correctness tests,not direct MacroF1 tests. Holm3/21/120families unchanged. No broad superiority claim from means alone.

## 11. Ablation

| scenario | pseudo_count_full_fit | pseudo_NEGATIF | pseudo_POSITIF | OOF_MacroF1_MNB | OOF_MacroF1_SVM | OOF_MacroF1_RF |
| --- | --- | --- | --- | --- | --- | --- |
| A0 | 0 | 0 | 0 | 0.710587 | 0.721806 | 0.672726 |
| A1 | 3169 | 2520 | 649 | 0.758994 | 0.723015 | 0.719574 |
| A2 | 2968 | 2423 | 545 | 0.775115 | 0.740752 | 0.716106 |
| A3 | 2231 | 1927 | 304 | 0.755721 | 0.733434 | 0.732494 |
| A4 | 1266 | 1112 | 154 | 0.765388 | 0.723348 | 0.706466 |

Same scenarios only; fold-local helpers/eligibility/TF-IDF. Quantity/imbalance conditions also updated,without test-based selection.

## 12. End-to-end

| model | accepted_human_VALID | accepted_valid_Macro F1 | end_to_end_correct_count | end_to_end_all_count | end_to_end_accuracy_all |
| --- | --- | --- | --- | --- | --- |
| MNB_human_only | 84 | 0.544962 | 183 | 300 | 0.61 |
| SVM_human_only | 84 | 0.572765 | 172 | 300 | 0.573333 |
| RF_human_only | 84 | 0.56633 | 180 | 300 | 0.6 |
| MNB_human_pseudo_current | 84 | 0.729099 | 190 | 300 | 0.633333 |
| SVM_human_pseudo_current | 84 | 0.563353 | 171 | 300 | 0.57 |
| RF_human_pseudo_current | 84 | 0.550962 | 173 | 300 | 0.576667 |
| Majority_NEGATIF | 84 | 0.436242 | 184 | 300 | 0.613333 |

All300denominator; EXCLUDE rejection is separate from main binary sentiment. Coverage and error counts above do not disappear when accepted-valid sentiment is reported.

## 13. Limitations

All11source videos overlap;comment membership separation is not video independence. Nonrepresentative sampling,34positive binary cases,near/thread dependence,few clusters,conditional CIs,historically selected fixed hyperparams,and preliminary semantic coding remain. New pseudo version lacks its own human audit; frozen1429audit cannot be transferred as a verified quality guarantee. Annotator dates/second independent annotation and calibration are incomplete. Additional test pernah diperiksa pada versi sebelum adjudikasi; ini update fixed protocol,bukan fresh confirmation holdout. Tidak ada koreksi repeated-look lintas versi. Paper/reference/language/template tasks remain outside this freeze.

## 14. Unresolved human decisions

0blank,0invalid,0RAGU_DOSPEM among17final decisions;0remaining text-conflict groups after adjudication. MBG4918 EXCLUDE is authoritative for eligibility; raw historical HS RAGU_DOSPEM is preserved as history,not a new hate-speech ground-truth decision. Final results are ready as a qualified evidence basis for paper revision. No manuscript changed; no new experiment,search,threshold choice or model selection.
