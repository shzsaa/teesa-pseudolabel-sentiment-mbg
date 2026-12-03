from pathlib import Path
import sys,json,hashlib,re
O=Path('revision_v2_local');sys.path[:0]=[str(O/'_packages'),str(O)]
import pandas as pd,numpy as np,joblib,nbformat
from scipy.stats import binomtest
from sklearn.metrics import confusion_matrix,accuracy_score,balanced_accuracy_score,f1_score
import final_analysis as f
import pending_freeze as pf
s=joblib.load(f.EVID/'FINAL_RESULTS_LOCKED_STATE.joblib');r=json.loads((O/'PENDING_FINAL_APPLICATION_RECEIPT.json').read_text(encoding='utf-8'));old=joblib.load(Path(r['archive'])/'before_state.joblib');checks=[]
def ck(name,test):
 checks.append({'check':name,'passed':bool(test)})
 if not test:raise AssertionError(name)
required=['PENDING_HUMAN_DECISIONS_APPLIED.xlsx','canonical_registry.xlsx','CANONICAL_REGISTRY_FINAL.md','PSEUDOLABEL_FINAL_SELECTED_CLEAN_FINAL.csv','PSEUDOLABEL_FINAL_CHANGELOG_FINAL.md','IMPACT_OF_PENDING_DECISIONS.xlsx','additional_test_model_results.xlsx','bootstrap_confidence_intervals.xlsx','mcnemar_results.xlsx','end_to_end_evaluation.xlsx','ablation_results.xlsx','pseudo_quantity_quality_imbalance_analysis.xlsx','error_analysis.xlsx','FINAL_REVISION_ANALYSIS_REPORT.md','FINAL_REVIEW_EVIDENCE_STATUS.xlsx','TA_Teesa_REVISION_ANALYSIS.ipynb','FINAL_RESULTS_LOCKED.md','PAPER_REVISION_MAP.md']
ck('all_requested_files_exist',all((O/n).exists() for n in required))
for name,h in r['human_workbook_hashes'].items():ck('human_workbook_unmodified:'+name,pf.sha(O/name)==h)
for name,h in r['unaffected_hashes'].items():ck('unaffected_output_byte_identical:'+name,pf.sha(O/name)==h)
ck('parameter_threshold_plan_unmodified',pf.sha(O/'FINAL_ANALYSIS_LOCKED_PLAN.json')==r['locked_plan_sha256'])
for row in pd.read_csv(O/'source_sha256.csv').to_dict('records'):ck('original_source_unmodified:'+row['relative_path'],pf.sha(Path(row['relative_path']))==row['sha256'])
d=pd.read_excel(O/'PENDING_HUMAN_DECISIONS.xlsx',sheet_name='HUMAN_REVIEW',keep_default_na=False);a=pd.read_excel(O/'PENDING_HUMAN_DECISIONS_APPLIED.xlsx',sheet_name='APPLIED',keep_default_na=False);labels=d.set_index('comment_id').final_human_label.astype(str).str.strip().str.upper().to_dict();raw=d.set_index('comment_id').final_human_label.to_dict()
ck('17_valid_manual_decisions',len(d)==17 and d.comment_id.is_unique and set(labels.values())<=pf.VALID and all(labels.values()))
ck('applied_values_equal_raw_workbook',a.set_index('comment_id').final_human_label.to_dict()==raw)
ck('all_decisions_applied_to_registry',all(s['canonical_all_human'].set_index('comment_id').loc[cid,'human_label']==v for cid,v in labels.items()))
ck('no_RAGU_final_decisions',sum(v=='RAGU_DOSPEM' for v in labels.values())==0)
ck('resolved_two_text_groups',all(labels[cid]=='EXCLUDE' for cid in ['MBG2456','MBG3476','MBG0552','MBG0692','MBG3402']))
ck('11_draft_decisions_applied',len(d[d.review_id.str.startswith('DR-')])==11)
ck('4918_final_EXCLUDE_not_forced_HS_label',labels['MBG4918']=='EXCLUDE')
ck('counts_match_adjudication',len(s['canonical_development_human'])==859 and len(s['canonical_all_human'])==1409 and len(s['human'])==669 and len(s['elig'])==852 and len(s['pool'])==3169)
ck('development_class_counts',s['canonical_development_human'].human_label.value_counts().to_dict()=={'NEGATIF':512,'EXCLUDE':187,'POSITIF':160})
ck('polarity_class_counts',s['human'].human_label.value_counts().to_dict()=={'NEGATIF':510,'POSITIF':159})
ck('eligibility_class_counts',s['elig'].eligibility.value_counts().to_dict()=={'VALID':669,'EXCLUDE':183})
ck('all_role_registry_unique',s['canonical_all_human'].comment_id.is_unique)
ck('evaluation_roles_never_training',not s['canonical_all_human'].loc[s['canonical_all_human'].role.ne('DEVELOPMENT_HUMAN_FINAL'),['used_final_polarity_training','used_final_eligibility_training']].to_numpy().any())
ck('eligibility_and_polarity_VALID_IDs_match',f.rp.ids(s['elig'][s['elig'].eligibility.eq('VALID')])==f.rp.ids(s['human']))
protected=pd.concat([s['test'],f.rp.load_csv('pseudo_audit_human_normalized.csv'),f.rp.source_sheet('dataset/uji_akhir_100_anotasi.xlsx')[['comment_id','text']],f.rp.source_sheet('dataset/uji_akhir_100_FINAL.xlsx')[['comment_id','text']]],ignore_index=True)
for name,data in [('polarity',s['human']),('eligibility',s['elig']),('pool',s['pool']),('pseudo',s['pseudo'])]:
 ck(name+'_no_test_or_audit_ID_overlap',not(f.rp.ids(data)&f.rp.ids(protected)));ck(name+'_no_test_or_audit_text_overlap',not(f.rp.texts(data)&f.rp.texts(protected)))
ck('retired_test_text1241_excluded','MBG1241' not in f.rp.ids(s['human']) and 'MBG1241' not in f.rp.ids(s['elig']))
ck('pool_exact_membership_unchanged',f.rp.ids(s['pool'])==f.rp.ids(old['pool']))
ck('pseudo_no_human_ID_text',not(f.rp.ids(s['pseudo'])&f.rp.ids(s['canonical_all_human'])) and not(f.rp.texts(s['pseudo'])&f.rp.texts(s['canonical_all_human'])))
ck('all_pseudo_ID_text_unique',s['pseudo'].comment_id.is_unique and s['pseudo'].text.map(f.rp.norm).is_unique)
ck('MBG0882_and4918_not_pseudo',not({'MBG0882','MBG4918'}&f.rp.ids(s['pseudo'])))
trace=f.rp.load_csv('final_helper_candidate_predictions_locked.csv');mask=trace.pred_LR.eq(trace.pred_SGD)&trace.confidence_min.ge(.60)&trace.prob_EXCLUDE.lt(.40)
ck('pseudo_rules_exact_same0.40_0.60',f.rp.ids(trace[mask])==f.rp.ids(s['pseudo']))
ck('minconfidence_is_minLRSGD',np.allclose(trace.confidence_min,np.minimum(trace.confidence_LR,trace.confidence_SGD)))
ck('only_existing_CV_scenarios',set(s['cv'].scenario)==set(old['cv'].scenario) and len(s['foldcounts'])==40)
for row in s['foldcounts'].to_dict('records'):
 train=set(str(row['training_IDs']).split(';'));val=set(str(row['validation_IDs']).split(';'));pseudo=set(str(row['pseudo_IDs']).split(';'))-{'','nan'};ck(f"fold_local_disjoint:{row['fold']}:{row['scenario']}",not(train&val or pseudo&val))
ck('audit_stats_identical',s['quality'].equals(old['quality']) and s['quality_ci'].equals(old['quality_ci']) and s['quality_tests'].equals(old['quality_tests']))
ck('original_results_identical',s['original_results'].equals(old['original_results']))
ck('additional_test_labels_text_membership_identical',s['test'][['comment_id','text','human_label']].equals(old['test'][['comment_id','text','human_label']]))
ck('test_distribution_still86_34_180',s['test'].human_label.value_counts().to_dict()=={'EXCLUDE':180,'NEGATIF':86,'POSITIF':34})
valid=s['test'].human_label.isin(f.LABELS).to_numpy();truth=s['binary'].human_label.to_numpy()
ck('same_model_configuration_names',set(s['results'].model)==set(old['results'].model))
for row in s['results'].to_dict('records'):
 name=row['model'];pred=np.asarray(s['predictions'][name])[valid];ck('metrics_recompute:'+name,np.isclose(accuracy_score(truth,pred),row['Accuracy']) and np.isclose(balanced_accuracy_score(truth,pred),row['Balanced Accuracy']) and np.isclose(f1_score(truth,pred,average='macro'),row['Macro F1']))
 if name!='Majority_NEGATIF':
  model=joblib.load(f.EVID/'locked_models'/(name+'.joblib'));algo=name.split('_')[0];p=model.named_steps['model'].get_params();ck('locked_hyperparameters:'+name,all(p[k]==v for k,v in f.PLAN[algo].items()));tf=model.named_steps['tfidf'].get_params();ck('locked_features:'+name,tf['ngram_range']==(1,2) and tf['min_df']==2 and tf['lowercase']);ck('serialized_model_predictions:'+name,np.array_equal(model.predict(s['test'].text.to_list()),s['predictions'][name]))
ck('baseline_predictions_unchanged',np.array_equal(s['predictions']['Majority_NEGATIF'],old['predictions']['Majority_NEGATIF']))
ck('baseline_metrics_unchanged',s['results'].set_index('model').loc['Majority_NEGATIF',['Accuracy','Balanced Accuracy','Macro F1']].equals(old['results'].set_index('model').loc['Majority_NEGATIF',['Accuracy','Balanced Accuracy','Macro F1']]))
ck('5000_bootstrap_same_seed',s['ci'].replicates.eq(5000).all() and s['ci'].seed.eq(42).all())
ck('confidence_interval_bounds',s['ci'].CI95_low.between(0,1).all() and s['ci'].CI95_high.between(0,1).all() and (s['ci'].CI95_low<=s['ci'].CI95_high).all())
for row in s['mcnemar'].to_dict('records'):
 b=row['b_A_correct_B_wrong'];c=row['c_A_wrong_B_correct'];ck('McNemar_exact:'+row['model_A']+'__'+row['model_B'],np.isclose(row['p_value'],binomtest(b,b+c,.5).pvalue if b+c else 1))
ck('eligibility_only_locked_threshold',s['pending_final_oof'].threshold_locked.eq(.4).all() and len(s['pending_final_oof'])==1)
ck('end_to_end_all300',s['end_to_end'].end_to_end_all_count.eq(300).all() and np.allclose(s['end_to_end'].end_to_end_accuracy_all,s['end_to_end'].end_to_end_correct_count/300))
ck('no_new_ablation_or_quantity_conditions',set(s['ablation'].scenario)==set(old['ablation'].scenario) and set(s['quantity'].condition)==set(old['quantity'].condition))
ch=pd.read_csv(O/'PSEUDOLABEL_FINAL_CHANGELOG_FINAL.csv');ck('pseudo49_in49_out_with_same_count',int(ch.change.eq('ADDED').sum())==49 and int(ch.change.eq('REMOVED').sum())==49 and len(s['pseudo'])==1266)
for sheet in ['errors','eligibility_errors','pipeline_errors_full_test']:
 e=pd.read_excel(O/'error_analysis.xlsx',sheet_name=sheet,keep_default_na=False);ck('anonymous_error_columns:'+sheet,not any(c in e.columns for c in ['comment_id','username','uniqueId','uid','cid','videoWebUrl']));ck('anonymous_error_mentions:'+sheet,not e.text.astype(str).str.contains(r'@\S',regex=True).any())
nb=nbformat.read(O/'TA_Teesa_REVISION_ANALYSIS.ipynb',as_version=4);nbformat.validate(nb);code=[cell for cell in nb.cells if cell.cell_type=='code'];ck('notebook18_sections_pass',len(code)==18 and all(c.execution_count for c in code) and not any(o.output_type=='error' for c in code for o in c.outputs));ck('notebook_relative_no_drive_workspace',not any('/workspace' in c.source or '/content/drive' in c.source for c in nb.cells))
ck('report16_sections',len(re.findall(r'^## \d+\.',(O/'FINAL_REVISION_ANALYSIS_REPORT.md').read_text(encoding='utf-8'),re.M))==16);ck('lock14_sections',len(re.findall(r'^## \d+\.',(O/'FINAL_RESULTS_LOCKED.md').read_text(encoding='utf-8'),re.M))==14)
for n in required:
 if n.endswith('.xlsx'):ck('readable_workbook:'+n,bool(pd.read_excel(O/n,sheet_name=None)))
pd.DataFrame(checks).to_csv(O/'FINAL_FREEZE_VALIDATION_CHECKS.csv',index=False,encoding='utf-8-sig');pd.DataFrame(checks).to_excel(f.EVID/'FINAL_FREEZE_VALIDATION_CHECKS.xlsx',index=False)
sys.stdout.reconfigure(encoding='utf-8');print('Final freeze validation:',len(checks),'PASS')
