from pathlib import Path
import sys,json,hashlib,re
O=Path('revision_v2_local');sys.path[:0]=[str(O/'_packages'),str(O)]
import pandas as pd,numpy as np,nbformat
from scipy.stats import binomtest
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,confusion_matrix
import final_analysis as f
s=f.joblib.load(f.EVID/'final_analysis_state.joblib');checks=[]
def ck(name,passed):
 checks.append({'check':name,'passed':bool(passed)})
 if not passed:raise AssertionError(name)
required=['human_annotation_validation.xlsx','pseudolabel_audit_before_after.xlsx','pseudolabel_audit_before_after.png','pseudolabel_confusion_matrix.png','PSEUDOLABEL_QUALITY_REPORT.md','additional_test_model_results.xlsx','bootstrap_confidence_intervals.xlsx','mcnemar_results.xlsx','end_to_end_evaluation.xlsx','end_to_end_confusion_matrix.png','ablation_results.xlsx','ablation_macro_f1.png','pseudo_quantity_quality_imbalance_analysis.xlsx','error_analysis.xlsx','original_vs_additional_test.xlsx','PENDING_HUMAN_DECISIONS.xlsx','FINAL_REVISION_ANALYSIS_REPORT.md','TA_Teesa_REVISION_ANALYSIS.ipynb']
ck('all_requested_outputs_exist',all((O/p).is_file() for p in required))
for n,h in f.PLAN['annotation_file_hashes'].items():ck('human_workbook_unchanged:'+n,hashlib.sha256((O/n).read_bytes()).hexdigest()==h)
for r in pd.read_csv(O/'source_sha256.csv').to_dict('records'):ck('original_source_unchanged:'+r['relative_path'],hashlib.sha256(Path(r['relative_path']).read_bytes()).hexdigest()==r['sha256'])
ck('no_missing_invalid_annotations',s['validation'].blank_cells.sum()==0 and s['validation'].invalid_after_authorized_mapping.sum()==0 and len(s['needs'])==0)
ck('human_distributions',s['validation'].set_index('total_rows').loc[150,['POSITIF','NEGATIF','EXCLUDE']].tolist()==[33,36,81] and s['validation'].set_index('total_rows').loc[300,['POSITIF','NEGATIF','EXCLUDE']].tolist()==[34,86,180])
ck('audit_partitions_sum150',sum(s['quality'].iloc[1][['correct','EXCLUDE_count','polarity_error_count']])==150)
ck('audit_reference49_40_11',s['quality'].iloc[0][['correct','EXCLUDE_count','polarity_error_count']].tolist()==[49,40,11])
ck('audit_after60_81_9',s['quality'].iloc[1][['correct','EXCLUDE_count','polarity_error_count']].tolist()==[60,81,9])
protected=pd.concat([s['test'],f.rp.load_csv('pseudo_audit_human_normalized.csv'),pd.read_excel(O/'PENDING_HUMAN_DECISIONS.xlsx',sheet_name='pending'),f.rp.source_sheet('dataset/uji_akhir_100_anotasi.xlsx'),f.rp.source_sheet('dataset/uji_akhir_100_FINAL.xlsx')],ignore_index=True)
for n,df in [('training_human',s['human']),('training_pseudo',s['pseudo']),('training_eligibility',s['elig']),('candidate_pool',s['pool'])]:
 ck(n+'_no_protected_ID',not(f.rp.ids(df)&f.rp.ids(protected)));ck(n+'_no_protected_text',not(f.rp.texts(df)&f.rp.texts(protected)))
ck('effective_training_counts',len(s['human'])==665 and len(s['elig'])==838 and len(s['pool'])==3169 and len(s['pseudo'])==1266)
original=f.rp.load_csv('canonical_polarity_training.csv').set_index('comment_id').human_label.to_dict();ck('retained_training_human_labels_unchanged',all(original[r['comment_id']]==r['human_label'] for r in s['human'].to_dict('records')))
trace=f.rp.load_csv('final_helper_candidate_predictions_locked.csv');mask=trace.pred_LR.eq(trace.pred_SGD)&trace.confidence_min.ge(.6)&trace.prob_EXCLUDE.lt(.4);ck('effective_pseudo_exact_rule_trace',f.rp.ids(trace[mask])==f.rp.ids(s['pseudo']));ck('confidence_min_is_min_prob',np.allclose(trace.confidence_min,np.minimum(trace.confidence_LR,trace.confidence_SGD)))
for r in s['foldcounts'].to_dict('records'):
 tr=set(str(r['training_IDs']).split(';'));va=set(str(r['validation_IDs']).split(';'));ps=set(str(r['pseudo_IDs']).split(';'))-{'','nan'};ck(f"CV_{r['fold']}_{r['scenario']}_disjoint",not(tr&va or ps&va))
ck('CV_40_fold_scenario_rows',len(s['foldcounts'])==40)
ck('all_downstream_retrained_locked',s['provenance'].status.eq('RETRAINED_LOCKED_PARAMETERS').all())
truth=s['binary'].human_label.to_numpy();valid=s['test'].human_label.isin(f.LABELS).to_numpy()
for r in s['results'].to_dict('records'):
 name=r['model'];p=np.asarray(s['predictions'][name])[valid];cm=confusion_matrix(truth,p,labels=f.LABELS)
 ck('model_metrics:'+name,np.isclose(accuracy_score(truth,p),r['Accuracy']) and np.isclose(balanced_accuracy_score(truth,p),r['Balanced Accuracy']) and np.isclose(f1_score(truth,p,average='macro'),r['Macro F1']) and cm.sum()==120)
 if name!='Majority_NEGATIF':
  model=f.joblib.load(f.EVID/'locked_models'/(name+'.joblib'));algo=name.split('_')[0];params=model.named_steps['model'].get_params();ck('locked_params:'+name,all(params[k]==v for k,v in f.PLAN[algo].items()));ck('saved_model_prediction_matches:'+name,np.array_equal(model.predict(s['test'].text.to_list()),s['predictions'][name]))
ck('primary_models7',int(s['results'].primary_model.sum())==7)
ck('bootstrap_bounds',s['ci'].CI95_low.between(0,1).all() and s['ci'].CI95_high.between(0,1).all() and (s['ci'].CI95_low<=s['ci'].CI95_high).all())
ck('bootstrap5000_fixedseed',s['ci'].replicates.eq(5000).all() and s['ci'].seed.eq(42).all())
for r in s['mcnemar'].to_dict('records'):
 b=r['b_A_correct_B_wrong'];c=r['c_A_wrong_B_correct'];ck('McNemar_exact:'+r['model_A']+'__'+r['model_B'],np.isclose(r['p_value'],binomtest(b,b+c,.5).pvalue if b+c else 1))
ck('end_to_end_partition',s['eligibility_test'].iloc[0].accepted_all==144 and s['eligibility_test'].iloc[0].accepted_human_VALID==83 and s['eligibility_test'].iloc[0].EXCLUDE_wrongly_accepted==61 and s['eligibility_test'].iloc[0].VALID_wrongly_rejected==37)
ck('end_to_end_accuracy_denominator300',s['end_to_end'].end_to_end_all_count.eq(300).all() and np.allclose(s['end_to_end'].end_to_end_accuracy_all,s['end_to_end'].end_to_end_correct_count/300))
for name in required:
 if name.endswith('.xlsx'):
  data=pd.read_excel(O/name,sheet_name=None);ck('workbook_readable:'+name,bool(data))
error=pd.read_excel(O/'error_analysis.xlsx',sheet_name='errors');ck('no_username_ID_columns_error_analysis',not any(c in error for c in ['comment_id','username','uniqueId','uid','cid','videoWebUrl']));ck('mentions_redacted_error_analysis',not error.text.astype(str).str.contains(r'@\S',regex=True).any())
nb=nbformat.read(O/'TA_Teesa_REVISION_ANALYSIS.ipynb',as_version=4);nbformat.validate(nb);code=[c for c in nb.cells if c.cell_type=='code'];ck('notebook18_sections_executed',len(code)==18 and all(c.execution_count for c in code) and not any(o.output_type=='error' for c in code for o in c.outputs));ck('notebook_relative_no_drive_workspace',not any('/content/drive' in c.source or '/workspace' in c.source for c in nb.cells))
ck('notebook_no_blind_writes',not any('rp.blind_audit(' in c.source or 'prepare_independent_blind(' in c.source for c in code))
ck('final_report16_sections',len(re.findall(r'^## \d+\.',(O/'FINAL_REVISION_ANALYSIS_REPORT.md').read_text(encoding='utf-8'),re.M))==16)
registry=f.rp.load_csv('human_annotation_registry_final.csv');ck('final_human_registry1399_unique',len(registry)==1399 and registry.comment_id.is_unique)
for col,expected in [('used_final_polarity_training',665),('used_final_eligibility_training',838)]:
 flags=registry[col].astype(str).str.lower().eq('true');ck('human_registry_training_flag:'+col,int(flags.sum())==expected and not flags[registry.role.ne('HISTORICAL_HUMAN_WITH_TRAINING_FLAGS')].any())
ck('eligibility_error_content_count98',len(pd.read_excel(O/'error_analysis.xlsx',sheet_name='eligibility_errors'))==98)
pd.DataFrame(checks).to_csv(O/'FINAL_VALIDATION_CHECKS.csv',index=False,encoding='utf-8-sig');pd.DataFrame(checks).to_excel(f.EVID/'FINAL_VALIDATION_CHECKS.xlsx',index=False)
print('Final validation:',len(checks),'PASS')
