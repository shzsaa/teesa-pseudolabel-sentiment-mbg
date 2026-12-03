"""Apply human adjudications; rerun affected locked analyses only; never edit human workbooks."""
from pathlib import Path
import sys,json,hashlib,shutil,re
OUT=Path('revision_v2_local');sys.path[:0]=[str(OUT/'_packages'),str(OUT)]
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support,accuracy_score,balanced_accuracy_score,f1_score
import final_analysis as fa
import revision_pipeline as rp
E=fa.EVID
DECISIONS=OUT/'PENDING_HUMAN_DECISIONS.xlsx'
VALID={'POSITIF','NEGATIF','EXCLUDE','RAGU_DOSPEM'}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def md(n,t):(OUT/n).write_text(t,encoding='utf-8')
def save(n,d):fa.csv(n,d)
def context():
 h=sha(DECISIONS);archive=E/'provenance'/('BEFORE_PENDING_FINAL_APPLY_'+h[:12]);archive.mkdir(parents=True,exist_ok=True)
 marker=archive/'before_state.joblib'
 if not marker.exists():
  shutil.copy2(E/'final_analysis_state.joblib',marker)
  for root in [OUT,E]:
   dest=archive/('root_outputs' if root==OUT else 'evidence_outputs');dest.mkdir(exist_ok=True)
   for p in root.iterdir():
    if p.is_file() and p.suffix in ['.xlsx','.csv','.md','.ipynb','.json','.png','.py']:
     shutil.copy2(p,dest/p.name)
  shutil.copy2(E/'cv_experiments_state.joblib',archive/'cv_experiments_state.joblib')
  modeldest=archive/'locked_models';modeldest.mkdir(exist_ok=True)
  for p in (E/'locked_models').glob('*.joblib'):shutil.copy2(p,modeldest/p.name)
 return archive,joblib.load(marker)

def apply_decisions():
 archive,before=context();d=pd.read_excel(DECISIONS,sheet_name='HUMAN_REVIEW',keep_default_na=False)
 required=['review_id','comment_id','text','source_file','previous_status','conflicting_labels','final_human_label','human_notes']
 assert list(d)==required and d.comment_id.is_unique and len(d)==17
 d['decision_analysis']=d.final_human_label.astype(str).str.strip().str.upper()
 bad=d[d.decision_analysis.eq('')|~d.decision_analysis.isin(VALID)]
 if len(bad):
  fa.book('PENDING_HUMAN_DECISIONS_APPLIED.xlsx',{'NEEDS_HUMAN_REVIEW':bad});raise RuntimeError('Blank/invalid human decisions; no guesses or final freeze permitted')
 historical=rp.load_csv('canonical_human.csv');master=pd.read_csv('dataset/dataset_mbg_master_setelah_hs.csv',keep_default_na=False);M=master.set_index('comment_id').to_dict('index');old=historical.set_index('comment_id').human_label.to_dict();h=historical.copy();applied=[]
 for r in d.to_dict('records'):
  cid=r['comment_id'];label=r['decision_analysis'];assert cid in M
  assert rp.norm(r['text'])==rp.norm(M[cid]['text'])
  if cid not in set(h.comment_id):
   record={k:'' for k in h.columns};record.update({'comment_id':cid,'text':r['text'],'videoWebUrl':M[cid]['videoWebUrl'],'source':'pending_human_final','human_label':label,'eligibility':'EXCLUDE' if label=='EXCLUDE' else 'VALID' if label in fa.LABELS else '','text_norm':rp.norm(r['text'])});h=pd.concat([h,pd.DataFrame([record])],ignore_index=True)
  else:
   mask=h.comment_id.eq(cid);h.loc[mask,'human_label']=label;h.loc[mask,'eligibility']='EXCLUDE' if label=='EXCLUDE' else 'VALID' if label in fa.LABELS else '';h.loc[mask,'source']=h.loc[mask,'source'].astype(str)+'; pending_human_final'
  action='UNRESOLVED_WITHHOLD_FROM_GROUND_TRUTH' if label=='RAGU_DOSPEM' else 'HUMAN_FINAL_OVERRIDES_PREVIOUS; '+('UPDATE_EXISTING_ID' if cid in old else 'ADD_NEW_HUMAN_ID')
  applied.append({'comment_id':cid,'previous_status':r['previous_status'],'final_human_label':r['final_human_label'],'action_taken':action,'affected_dataset':'canonical human; eligibility/polarity training where eligible; pool exclusions','notes':f"Analysis label={label}; prior canonical label={old.get(cid,'not in previous canonical human')}; original workbook value unchanged. HS historical status is not rewritten by sentiment adjudication.",'review_id':r['review_id']})
 h['text_norm']=h.text.map(rp.norm);assert h.comment_id.is_unique
 decision_map=d.set_index('comment_id').decision_analysis.to_dict();h['pending_final_label_raw']=h.comment_id.map(d.set_index('comment_id').final_human_label).fillna('')
 # Retain evaluations/audit-only roles; new decisions never move test data into training.
 allh=rp.load_csv('human_annotation_registry_final.csv');allh=allh.drop(columns=['used_final_polarity_training','used_final_eligibility_training'],errors='ignore');base_ids=set(h.comment_id)
 outside=allh[~allh.comment_id.isin(base_ids)].copy();base=h[['comment_id','text','videoWebUrl','human_label']].copy();base['role']='DEVELOPMENT_HUMAN_FINAL';allh=pd.concat([base,outside],ignore_index=True)
 allh['decision_source']=np.where(allh.comment_id.isin(decision_map),'PENDING_HUMAN_DECISIONS.xlsx [HUMAN_REVIEW]','previous confirmed human evidence')
 allh['final_human_label_raw']=allh.comment_id.map(d.set_index('comment_id').final_human_label).fillna('')
 # Apply an unresolved adjudication to every use of that ID, never fill it from a model.
 for cid,y in decision_map.items():allh.loc[allh.comment_id.eq(cid),'human_label']=y
 assert allh.comment_id.is_unique
 # Test membership is used only as exclusion metadata, not for fitting or rule selection.
 retired=rp.source_sheet('dataset/uji_akhir_100_anotasi.xlsx')[['comment_id','text']]
 current=rp.source_sheet('dataset/uji_akhir_100_FINAL.xlsx')[['comment_id','text']]
 additional=before['test'][['comment_id','text']]
 tests=pd.concat([retired,current,additional],ignore_index=True);testids=rp.ids(tests);testtexts=rp.texts(tests)
 hsids=set(master.loc[master.hasil_hs.eq('HATE SPEECH')|master.label_final.eq('HATE SPEECH'),'comment_id'])
 base=h[h.human_label.isin(fa.ALL)&~h.comment_id.isin(testids|hsids)&~h.text_norm.isin(testtexts)].copy()
 base['eligibility']=np.where(base.human_label.eq('EXCLUDE'),'EXCLUDE','VALID')
 badelig=set(base.groupby('text_norm').eligibility.nunique().loc[lambda a:a>1].index)
 elig=base[base.text_norm.ne('')&~base.text_norm.isin(badelig)].drop_duplicates('text_norm').copy()
 pol=base[base.human_label.isin(fa.LABELS)].copy();badpol=set(pol.groupby('text_norm').human_label.nunique().loc[lambda a:a>1].index)
 pol=pol[pol.text_norm.ne('')&~pol.text_norm.isin(badelig|badpol)].drop_duplicates('text_norm').copy()
 unresolved_ids=set(allh.loc[allh.human_label.eq('RAGU_DOSPEM'),'comment_id'])
 # Every human-labeled ID/text includes audit and both evaluation sets; no labels from them are fitted.
 protected_ids=rp.ids(allh)|testids|hsids;protected_texts=rp.texts(allh)|testtexts
 pool=master[~master.comment_id.isin(protected_ids)&~master.text.map(rp.norm).isin(protected_texts)].copy();pool=pool[pool.text.map(rp.norm).ne('')&~pool.text.map(rp.norm).duplicated()].copy()
 for df in [elig,pol,pool]:assert not(rp.ids(df)&testids or rp.texts(df)&testtexts)
 assert not(rp.ids(pol)&rp.ids(outside) or rp.ids(elig)&rp.ids(outside))
 allh['used_final_polarity_training']=allh.comment_id.isin(rp.ids(pol));allh['used_final_eligibility_training']=allh.comment_id.isin(rp.ids(elig))
 save('canonical_human_FINAL.csv',h);save('canonical_eligibility_FINAL.csv',elig);save('canonical_polarity_training_FINAL.csv',pol);save('human_annotation_registry_FINAL.csv',allh);save('pseudolabel_pool_clean_FINAL.csv',pool)
 fa.book('PENDING_HUMAN_DECISIONS_APPLIED.xlsx',{'APPLIED':pd.DataFrame(applied),'validation':pd.DataFrame([{'rows':len(d),'blank':0,'invalid':0,'RAGU_DOSPEM':int(d.decision_analysis.eq('RAGU_DOSPEM').sum()),'POSITIF':int(d.decision_analysis.eq('POSITIF').sum()),'NEGATIF':int(d.decision_analysis.eq('NEGATIF').sum()),'EXCLUDE':int(d.decision_analysis.eq('EXCLUDE').sum()),'source_sha256':sha(DECISIONS),'normalization':'case/whitespace only in derived analysis; raw source untouched'}]),'remaining_text_conflicts':pd.DataFrame([{'normalized_text':t,'task':'eligibility' if t in badelig else 'polarity'} for t in sorted(badelig|badpol)])})
 # Inspect all pool/pseudo snapshots; legacy files remain explicitly historical, not active.
 hits=[]
 for name in ['pseudolabel_pool_clean.csv','pseudolabel_pool_after_test_reservation.csv','final_ablation_candidate_pool.csv','PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv','final_training_pseudo_effective.csv']:
  df=rp.load_csv(name);hit=df[df.comment_id.isin(set(decision_map))|df.text.map(rp.norm).isin(set(d.text.map(rp.norm)))]
  for r in hit.to_dict('records'):
   matches=d[d.comment_id.eq(r['comment_id'])|d.text.map(rp.norm).eq(rp.norm(r['text']))]
   labels=matches.decision_analysis.unique().tolist();machine=r.get('pseudo_label',r.get('label',''))
   hits.append({'snapshot':name,'comment_id':r['comment_id'],'normalized_text':rp.norm(r['text']),'human_decisions':';'.join(labels),'existing_pseudo_label':machine,'conflict':bool(machine and machine not in labels),'action':'HUMAN OVERRIDES; exclude all human-owned IDs/text from active pool/pseudo; preserve historical audit snapshot'})
 fa.book('PENDING_PSEUDO_MEMBERSHIP_AUDIT.xlsx',{'snapshot_hits':pd.DataFrame(hits),'active_exclusion_checks':pd.DataFrame([{'active_pool_rows':len(pool),'new_human_ID_overlap':len(rp.ids(pool)&set(decision_map)),'new_human_text_overlap':len(rp.texts(pool)&set(d.text.map(rp.norm)))}])})
 counts={'master':len(master),'canonical_development_human':len(h),'canonical_all_human_registry':len(allh),'development_human_distribution':h.human_label.value_counts().to_dict(),'all_human_distribution':allh.human_label.value_counts().to_dict(),'eligibility':len(elig),'eligibility_distribution':elig.eligibility.value_counts().to_dict(),'polarity_training':len(pol),'polarity_distribution':pol.human_label.value_counts().to_dict(),'active_unlabeled_pool':len(pool),'unresolved_human':len(unresolved_ids),'remaining_text_conflict_groups':len(badelig|badpol)}
 impact=[]
 for name,oldn,newn,affected,reason in [('human polarity training',len(before['human']),len(pol),not before['human'][['comment_id','human_label']].reset_index(drop=True).equals(pol[['comment_id','human_label']].reset_index(drop=True)),'Adjudicated POS/NEG become eligible; resolved EXCLUDE text groups no longer ambiguous'),('eligibility training',len(before['elig']),len(elig),True,'Final human decisions replace conflicting/draft/HS-uncertain eligibility; dedup after adjudication'),('pseudo-label pool',len(before['pool']),len(pool),rp.ids(before['pool'])!=rp.ids(pool),'All17 cases were already quarantined from active candidates; legacy snapshots may still contain human-owned records'),('pseudo-label final',len(before['pseudo']),np.nan,True,'Helper training data changed; recompute same0.40/0.60 acceptance, no threshold selection'),('audit pseudo-label',150,150,False,'Frozen audited1429 artifact, KEY and human audit decisions unchanged; statistics retained'),('original final test',100,100,False,'Membership,labels and saved original results preserved; not re-evaluated or tuned'),('additional independent test',300,300,False,'Data/labels remain300 with120 binary; model predictions rerun only because training changed'),('ablation',len(before['cv']),len(before['cv']),True,'Existing A0-A4/balanced/high-confidence/size-match CV needs fold-local refit on changed humans'),('end-to-end',len(before['end_to_end']),len(before['end_to_end']),True,'Eligibility838 changed and sentiment models retrained'),('model training',len(before['provenance']),len(before['provenance']),True,'Same15 locked model fits; no search or new configuration'),('bootstrap and McNemar',len(before['ci']),len(before['ci']),True,'Model predictions change; same5000 resamples and paired comparison families'),('class imbalance analysis',len(before['quantity']),len(before['quantity']),True,'Existing conditions only; changed class counts and current pseudo'),('error analysis',len(before['errors']),np.nan,True,'Interpret changed predictions, retaining human labels and anonymization')]:impact.append({'analysis':name,'affected_yes_no':'YES' if affected else 'NO','reason':reason,'old_count':oldn,'new_count':newn,'rerun_required':'YES' if affected else 'NO'})
 impact=pd.DataFrame(impact);fa.book('IMPACT_OF_PENDING_DECISIONS.xlsx',{'impact':impact,'data_counts':pd.DataFrame([{'item':k,'value':str(v)} for k,v in counts.items()])})
 receipt={'pending_workbook_sha256':sha(DECISIONS),'archive':archive.as_posix(),'locked_plan_sha256':sha(OUT/'FINAL_ANALYSIS_LOCKED_PLAN.json'),'counts':counts,'unaffected_hashes':{n:sha(OUT/n) for n in ['pseudolabel_audit_before_after.xlsx','pseudolabel_audit_before_after.png','pseudolabel_confusion_matrix.png','PSEUDOLABEL_QUALITY_REPORT.md','original_vs_additional_test.xlsx','human_annotation_validation.xlsx']},'human_workbook_hashes':{n:sha(OUT/n) for n in ['PENDING_HUMAN_DECISIONS.xlsx','AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx','FINAL_TEST_ADDITIONAL_BLIND.xlsx']}}
 (OUT/'PENDING_FINAL_APPLICATION_RECEIPT.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False),encoding='utf-8')
 print('Applied human decisions:',json.dumps(counts,ensure_ascii=False),flush=True)
 return before,h,allh,elig,pol,pool,impact,receipt

def locked_eligibility_oof(elig):
 model,_=fa.rt.models();y=elig.eligibility.to_numpy();cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=42);pe=cross_val_predict(model,elig.text.to_list(),y,cv=cv,method='predict_proba',n_jobs=1)[:,list(np.unique(y)).index('EXCLUDE')];pred=np.where(pe>=.4,'EXCLUDE','VALID');pr,rc,f,s=precision_recall_fscore_support(y,pred,labels=['EXCLUDE','VALID'],zero_division=0);cm=confusion_matrix(y,pred,labels=['VALID','EXCLUDE'])
 row={'threshold_locked':.4,'n':len(y),'Accuracy':accuracy_score(y,pred),'Balanced Accuracy':balanced_accuracy_score(y,pred),'Macro F1':f1_score(y,pred,average='macro'),'precision_EXCLUDE':pr[0],'recall_EXCLUDE':rc[0],'F1_EXCLUDE':f[0],'precision_VALID':pr[1],'recall_VALID':rc[1],'F1_VALID':f[1],'VALID_wrongly_rejected':int(cm[0,1]),'EXCLUDE_wrongly_accepted':int(cm[1,0]),'coverage':float((pred=='VALID').mean()),'rule_selection':'NONE; locked threshold only; no search'}
 fa.book('ELIGIBILITY_LOCKED_THRESHOLD_FINAL.xlsx',{'locked_OOF':pd.DataFrame([row]),'per_comment':pd.DataFrame({'comment_id':elig.comment_id,'human_eligibility':y,'OOF_prob_EXCLUDE':pe,'prediction':pred})});save('eligibility_locked_threshold_FINAL.csv',pd.DataFrame([row]));fa.draw_cm(cm,['VALID','EXCLUDE'],['VALID','EXCLUDE'],f'Final human OOF n={len(y)} | locked threshold0.40',E/'eligibility_cm_t040.png')
 return pd.DataFrame([row])

def rerun_affected():
 before,h,allh,elig,human,pool,impact,receipt=apply_decisions()
 # A different human/eligibility input invalidates the existing CV signature automatically.
 cv,foldcounts,fullsets=fa.cv_experiments(human,elig,pool);pseudo=fullsets['A4'].rename(columns={'label':'pseudo_label'}).copy();fa.helper_scenarios(human,elig,pool,export=True)
 trace=rp.load_csv('final_helper_candidate_predictions_locked.csv');pseudo=pseudo.merge(trace[['comment_id','pred_LR','pred_SGD','confidence_LR','confidence_SGD','confidence_min','prob_EXCLUDE','model_agreement']],on='comment_id',validate='one_to_one')
 assert not(rp.ids(pseudo)&rp.ids(allh) or rp.texts(pseudo)&rp.texts(allh))
 save('PSEUDOLABEL_FINAL_SELECTED_CLEAN_FINAL.csv',pseudo);save('final_training_pseudo_effective.csv',pseudo);save('final_training_human_frozen.csv',human);save('final_training_eligibility_frozen.csv',elig);save('final_ablation_candidate_pool.csv',pool)
 test,binary,results,provenance,predictions,models=fa.train_and_evaluate(human,elig,pool,pseudo,before['test'],fullsets)
 ci,mc,deltas=fa.bootstrap_and_paired(test,binary,results,predictions);er,e2e=fa.end_to_end(test,predictions,elig);ab,q=fa.ablation_and_quantity(cv,foldcounts,fullsets,human,results);errors,errorcounts=fa.error_analysis(test,predictions);oof=locked_eligibility_oof(elig)
 state=dict(before);state.update({'human':human,'elig':elig,'pool':pool,'pseudo':pseudo,'cv':cv,'foldcounts':foldcounts,'fullsets':fullsets,'test':test,'binary':binary,'results':results,'provenance':provenance,'predictions':predictions,'ci':ci,'mcnemar':mc,'paired_deltas':deltas,'eligibility_test':er,'end_to_end':e2e,'ablation':ab,'quantity':q,'errors':errors,'errorcounts':errorcounts,'pending_final_oof':oof,'pending_application':receipt,'canonical_development_human':h,'canonical_all_human':allh})
 joblib.dump(state,E/'final_analysis_state.joblib');joblib.dump(state,E/'FINAL_RESULTS_LOCKED_STATE.joblib')
 impact.loc[impact.analysis.eq('pseudo-label final'),'new_count']=len(pseudo);impact.loc[impact.analysis.eq('error analysis'),'new_count']=len(errors)
 fa.book('IMPACT_OF_PENDING_DECISIONS.xlsx',{'impact':impact,'model_metric_changes':before['results'][['model','Accuracy','Balanced Accuracy','Macro F1']].merge(results[['model','Accuracy','Balanced Accuracy','Macro F1']],on='model',suffixes=('_before','_after'))})
 for n,v in receipt['unaffected_hashes'].items():assert sha(OUT/n)==v,'Unchanged analysis was modified: '+n
 for n,v in receipt['human_workbook_hashes'].items():assert sha(OUT/n)==v,'Human workbook was modified: '+n
 print('Affected analyses rerun; unaffected audit/original-test outputs and all human workbooks byte-identical.',flush=True)
 return state,before,impact

if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');rerun_affected()
