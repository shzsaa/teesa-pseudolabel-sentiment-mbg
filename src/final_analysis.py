"""Final authorized analysis; no writes to datasets, original notebooks, or human workbooks."""
from pathlib import Path
import sys,json,hashlib,collections,re,time,shutil
OUT=Path('revision_v2_local');sys.path[:0]=[str(OUT/'_packages'),str(OUT)]
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.stats import binomtest,fisher_exact
from sklearn.metrics import (accuracy_score,balanced_accuracy_score,precision_recall_fscore_support,f1_score,confusion_matrix)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import LinearSVC
from sklearn.ensemble import RandomForestClassifier
import joblib
import revision_pipeline as rp
import analysis_runtime as rt
EVID=OUT/'evidence_final';EVID.mkdir(exist_ok=True)
PLAN=json.loads((OUT/'FINAL_ANALYSIS_LOCKED_PLAN.json').read_text(encoding='utf-8'))
SEED=PLAN['seed'];LABELS=['NEGATIF','POSITIF'];ALL=['NEGATIF','POSITIF','EXCLUDE']

def csv(name,df):df.to_csv(OUT/name,index=False,encoding='utf-8-sig')
def book(name,sheets):
 with pd.ExcelWriter(OUT/name,engine='openpyxl') as w:
  for sn,df in sheets.items():
   if not len(df.columns):df=pd.DataFrame(columns=['status'])
   df.to_excel(w,sheet_name=sn[:31],index=False);ws=w.sheets[sn[:31]];ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
   for c in ws.columns:ws.column_dimensions[c[0].column_letter].width=min(60,max(15,len(str(c[0].value or ''))+2))
def md(name,text):(OUT/name).write_text(text,encoding='utf-8')
def table(df):
 cols=list(df);fmt=lambda x:str(x).replace('|','/').replace('\n',' ')
 return '| '+' | '.join(map(fmt,cols))+' |\n| '+' | '.join(['---']*len(cols))+' |\n'+'\n'.join('| '+' | '.join(fmt(r[c]) for c in cols)+' |' for r in df.to_dict('records'))
def counts(df,col):return df[col].value_counts().to_dict()
def holm(p):
 p=np.asarray(p,float);order=np.argsort(p);out=np.empty(len(p));running=0
 for j,i in enumerate(order):running=max(running,(len(p)-j)*p[i]);out[i]=min(1,running)
 return out
def wilson(k,n):
 if not n:return np.nan,np.nan
 z=1.959963984540054;v=k/n;den=1+z*z/n;center=(v+z*z/(2*n))/den;half=z*np.sqrt(v*(1-v)/n+z*z/(4*n*n))/den
 return max(0,center-half),min(1,center+half)
def draw_cm(cm,rows,cols,title,path):
 fig,ax=plt.subplots(figsize=(7,6));im=ax.imshow(cm,cmap='Blues');ax.set_xticks(range(len(cols)),cols);ax.set_yticks(range(len(rows)),rows);ax.set(xlabel='Prediction',ylabel='Human label',title=title)
 for (i,j),n in np.ndenumerate(cm):ax.text(j,i,str(n),ha='center',va='center',fontsize=17,color='white' if n>cm.max()/2 else 'black')
 fig.colorbar(im,ax=ax,fraction=.04);fig.tight_layout();fig.savefig(path,dpi=180);plt.close(fig)

def validate_annotations():
 mapping=PLAN['label_mapping_authorized_by_user'];summary=[];tables={};needs=[];joinchecks=[]
 for name,key,idcol,tag in [('AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx','AUDIT_PSEUDOLABEL_FINAL_150_KEY.csv','audit_id','pseudo_audit'),('FINAL_TEST_ADDITIONAL_BLIND.xlsx','FINAL_TEST_ADDITIONAL_KEY.csv','test_id','additional_test')]:
  b=pd.read_excel(OUT/name,keep_default_na=False);k=rp.load_csv(key);b['human_label_raw']=b.label_final_manusia;b['human_label']=b.label_final_manusia.astype(str).str.strip().map(lambda v:v.upper() if v.upper() in ALL else mapping.get(v.lower(),''));b['annotation_status']=np.where(b.human_label.isin(ALL),'VALID','NEEDS_HUMAN_REVIEW')
  blanks=b.label_final_manusia.astype(str).str.strip().eq('');invalid=b.annotation_status.ne('VALID')
  summary.append({'file':name,'total_rows':len(b),'POSITIF':int(b.human_label.eq('POSITIF').sum()),'NEGATIF':int(b.human_label.eq('NEGATIF').sum()),'EXCLUDE':int(b.human_label.eq('EXCLUDE').sum()),'blank_cells':int(blanks.sum()),'invalid_after_authorized_mapping':int(invalid.sum()),'raw_noncanonical_values':int(~b.human_label_raw.isin(ALL).sum()) if False else int((~b.human_label_raw.isin(ALL)).sum()),'mapping':'user authorized; source workbook unchanged'})
  for r in b[invalid].to_dict('records'):needs.append(dict(r,source_file=name))
  assert b[idcol].is_unique and b.comment_id.is_unique and k[idcol].is_unique and k.comment_id.is_unique
  assert dict(zip(b[idcol],b.comment_id))==dict(zip(k[idcol],k.comment_id))
  m=b.merge(k,on=[idcol,'comment_id'],validate='one_to_one',suffixes=('','_key'))
  assert (m.text.map(rp.norm)==m.text_key.map(rp.norm)).all(),'Text identity changed relative to key'
  joinchecks.append({'file':name,'one_to_one_ID_match':True,'normalized_text_matches_key':True,'matched_count':len(m)})
  tables[tag]=m;csv(tag+'_human_normalized.csv',b)
 book('human_annotation_validation.xlsx',{'summary':pd.DataFrame(summary),'raw_to_analysis_pseudo':tables['pseudo_audit'][['audit_id','comment_id','human_label_raw','human_label','annotation_status']],'raw_to_analysis_test':tables['additional_test'][['test_id','comment_id','human_label_raw','human_label','annotation_status']],'NEEDS_HUMAN_REVIEW':pd.DataFrame(needs),'join_checks':pd.DataFrame(joinchecks),'authorized_mapping':pd.DataFrame([{'raw':k,'analysis_label':v} for k,v in mapping.items()])})
 return tables,pd.DataFrame(summary),pd.DataFrame(needs)

def quality_audit(data):
 new=data[data.annotation_status.eq('VALID')].copy();new['correct']=new.pseudo_label.eq(new.human_label);new['is_exclude']=new.human_label.eq('EXCLUDE');new['polarity_error']=~new.correct&~new.is_exclude
 old=rp.source_sheet('dataset/hasil_audit_pseudolabel_100.xlsx');old['human_label']=old.label_final_manusia.astype(str).str.strip().str.upper();old['correct']=old.pseudo_label.eq(old.human_label);old['is_exclude']=old.human_label.eq('EXCLUDE');old['polarity_error']=~old.correct&~old.is_exclude
 rows=[];metrics=[]
 for name,df in [('BEFORE_eligibility',old),('AFTER_eligibility',new)]:
  n=len(df);valid=~df.is_exclude;row={'stage':name,'n':n,'correct':int(df.correct.sum()),'exact_agreement':df.correct.mean(),'EXCLUDE_count':int(df.is_exclude.sum()),'EXCLUDE_rate':df.is_exclude.mean(),'polarity_error_count':int(df.polarity_error.sum()),'polarity_error_rate':df.polarity_error.mean(),'human_VALID':int(valid.sum()),'conditional_polarity_precision':df.loc[valid,'correct'].mean()};rows.append(row)
  for metric,k,d in [('overall_correct_pseudo',int(df.correct.sum()),n),('EXCLUDE_rate',int(df.is_exclude.sum()),n),('polarity_error_rate',int(df.polarity_error.sum()),n)]+[(f'precision_{y}',int(df.loc[df.pseudo_label.eq(y),'correct'].sum()),int(df.pseudo_label.eq(y).sum())) for y in LABELS]+[('conditional_polarity_precision',int(df.correct.sum()),int(valid.sum()))]+[(f'conditional_precision_{y}',int(df.loc[df.pseudo_label.eq(y),'correct'].sum()),int((df.pseudo_label.eq(y)&valid).sum())) for y in LABELS]:
   lo,hi=wilson(k,d);metrics.append({'stage':name,'metric':metric,'numerator':k,'denominator':d,'estimate':k/d if d else np.nan,'CI95_low':lo,'CI95_high':hi,'method':'Wilson binomial interval; overall sample-mix descriptive'})
 summary=pd.DataFrame(rows);cis=pd.DataFrame(metrics);tests=[]
 for m,col in [('exact_agreement','correct'),('EXCLUDE_rate','is_exclude'),('polarity_error_rate','polarity_error')]:
  a=int(old[col].sum());b=int(new[col].sum());res=fisher_exact([[a,len(old)-a],[b,len(new)-b]],alternative='two-sided');tests.append({'metric':m,'before':a/len(old),'after':b/len(new),'difference_after_minus_before':b/len(new)-a/len(old),'odds_ratio_before_vs_after':float(res.statistic),'p_value':float(res.pvalue),'interpretation':'Exploratory unpaired comparison; different class sampling fractions and shared videos prevent causal attribution'})
 tests=pd.DataFrame(tests);tests['p_Holm']=holm(tests.p_value)
 # Design-aware sensitivity: fixed audit strata, final-pseudo class weights.
 pop=rp.load_csv('PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv');weights=pop.pseudo_label.value_counts(normalize=True).to_dict();rng=np.random.default_rng(SEED);B=PLAN['bootstrap_replicates'];weighted=[]
 for metric,col in [('correct','correct'),('EXCLUDE_rate','is_exclude'),('polarity_error_rate','polarity_error')]:
  draws=np.zeros(B);point=0;sampledraw=np.zeros(B)
  for y,g in new.groupby('pseudo_label'):
   v=g[col].to_numpy(float);means=v[rng.integers(0,len(v),size=(B,len(v)))].mean(axis=1);point+=weights[y]*v.mean();draws+=weights[y]*means;sampledraw+=len(g)/len(new)*means
  lo,hi=np.quantile(draws,[.025,.975]);sl,sh=np.quantile(sampledraw,[.025,.975]);weighted.append({'metric':metric,'final_pseudo_design_weighted_estimate':point,'weighted_CI95_low':lo,'weighted_CI95_high':hi,'sample_stratified_bootstrap_CI95_low':sl,'sample_stratified_bootstrap_CI95_high':sh,'method':'5000 fixed-stratum resamples seed42; weights reflect frozen1429 final, not TikTok population; no finite-population correction'})
 cm=pd.crosstab(new.human_label,new.pseudo_label).reindex(index=ALL,columns=LABELS,fill_value=0)
 book('pseudolabel_audit_before_after.xlsx',{'before_after':summary,'CI95':cis,'before_after_tests':tests,'design_weighted_sensitivity':pd.DataFrame(weighted),'confusion_human_by_pseudo':cm.reset_index(),'audited_records':new[['audit_id','comment_id','human_label_raw','human_label','pseudo_label','correct','is_exclude','polarity_error']],'old_audit_reference':old[['comment_id','human_label','pseudo_label','correct','is_exclude','polarity_error']]})
 fig,ax=plt.subplots(figsize=(9,5));x=np.arange(3);width=.36
 for j,(name,row) in enumerate(summary.iterrows()):
  v=[row.exact_agreement,row.EXCLUDE_rate,row.polarity_error_rate];bars=ax.bar(x+(j-.5)*width,v,width,label=row.stage)
  for bar,val in zip(bars,v):ax.text(bar.get_x()+bar.get_width()/2,val+.012,f'{val:.1%}',ha='center',fontsize=10)
 ax.set_xticks(x,['Correct overall','Human EXCLUDE','Wrong polarity']);ax.set(ylim=(0,1),ylabel='Sample proportion',title='Pseudo audit before vs after eligibility\nDifferent stratified samples; descriptive, not causal');ax.legend();fig.tight_layout();fig.savefig(OUT/'pseudolabel_audit_before_after.png',dpi=180);plt.close(fig)
 draw_cm(cm.to_numpy(),ALL,LABELS,'Pseudo audit: human label vs frozen pseudo',OUT/'pseudolabel_confusion_matrix.png')
 md('PSEUDOLABEL_QUALITY_REPORT.md',f'''# Kualitas pseudo-label sebelum dan sesudah filtering

{table(summary.round(6))}

Audit akhir150:60/150 tepat (40%),81/150 EXCLUDE (54%),9/150 salah polaritas (6%). Precision pseudo NEGATIF32/100=32%; POSITIF28/50=56%. Conditional precision pada human VALID60/69=86.96%; ini **bukan** overall accuracy40%. Audit awal49% tepat,40% EXCLUDE,11% salah polaritas; conditional49/60=81.67%. Ketepatan polaritas bersyarat dapat tampak tinggi sambil banyak komentar sebenarnya tidak layak diklasifikasikan.

{table(cis.round(6))}

{table(tests.round(6))}

Angka conditional per kelas pada audit awal: NEGATIF36/38=94.74% dan POSITIF13/22=59.09%; keduanya mengeluarkan EXCLUDE dari denominator. Angka overall precision awal yang menghitung EXCLUDE sebagai kesalahan adalah36/70=51.43% dan13/30=43.33%. Audit akhir conditional NEGATIF32/37=86.49%, POSITIF28/32=87.50%.

Wilson95% CI disediakan untuk proporsi. Karena audit final disampling100 predicted NEGATIF/50 predicted POSITIF, overall40% adalah proporsi sampel yang komposisinya ditentukan desain, bukan otomatis estimasi seluruh1429 pseudo. Sheet design_weighted_sensitivity memberi estimasi berbobot kelas final dan bootstrap berstrata5000,seed42; interval ini juga tidak mewakili populasi TikTok. Precision tiap predicted class memiliki denominator100/50; EXCLUDE dihitung sebagai pseudo yang tidak benar, bukan dibuang dari denominator precision.

Perbandingan before/after memakai Fisher dua sisi dan Holm untuk3 indikator. Sampel berbeda, komposisi predicted-class berbeda (awal70/30 vs100/50), serta video sumber beririsan. Uji ini eksploratif dengan asumsi antarunit yang terbatas; tidak mengidentifikasi efek kausal filtering. Hasil yang diamati tidak mendukung klaim bahwa filtering telah meningkatkan overall correctness: proporsi tepat turun9 poin dan EXCLUDE naik14 poin, sedangkan salah polaritas turun5 poin. Peningkatan conditional precision saja tidak membuktikan keberhasilan seleksi eligibility. Jangan menyamakan tidak signifikan dengan bukti kesetaraan.

Referensi metode: [SciPy Fisher exact](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html), [SciPy binomial intervals](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html). Nilai mentah manusia tidak diubah; pemetaan positive/negative/e disahkan pengguna dan dicatat pada validation workbook.
''')
 return summary,cis,tests

def make_model(algo):
 if algo=='MNB':clf=MultinomialNB(alpha=PLAN['MNB']['alpha'])
 elif algo=='SVM':clf=LinearSVC(**PLAN['SVM'])
 else:clf=RandomForestClassifier(**PLAN['RF'],n_jobs=2)
 return Pipeline([('tfidf',TfidfVectorizer(lowercase=True,ngram_range=(1,2),min_df=2)),('model',clf)])

def metric_row(y,pred):
 y=np.asarray(y);pred=np.asarray(pred)
 if not len(y):return {'support':0,'Accuracy':np.nan,'Balanced Accuracy':np.nan,'Macro Precision':np.nan,'Macro Recall':np.nan,'Macro F1':np.nan}
 pr,rc,f,s=precision_recall_fscore_support(y,pred,labels=LABELS,zero_division=0);cm=confusion_matrix(y,pred,labels=LABELS)
 out={'support':len(y),'Accuracy':accuracy_score(y,pred),'Balanced Accuracy':float(rc.mean()) if all(s) else np.nan,'Macro Precision':float(pr.mean()),'Macro Recall':float(rc.mean()),'Macro F1':float(f.mean()),'support_NEGATIF':int(s[0]),'support_POSITIF':int(s[1]),'NEG_correct':int(cm[0,0]),'NEG_to_POS':int(cm[0,1]),'POS_to_NEG':int(cm[1,0]),'POS_correct':int(cm[1,1])}
 for i,lab in enumerate(LABELS):out.update({f'Precision {lab}':pr[i],f'Recall {lab}':rc[i],f'F1 {lab}':f[i]})
 return out

def training_inputs(audit):
 if (OUT/'PENDING_HUMAN_DECISIONS_APPLIED.xlsx').exists():
  raise RuntimeError('Human adjudications have been applied. Use pending_freeze.py and the final freeze notebook; legacy preparation must not overwrite human workbooks.')
 human=rp.load_csv('canonical_polarity_training.csv');elig=rp.load_csv('canonical_eligibility.csv');pool=rp.load_csv('pseudolabel_pool_after_test_reservation.csv');frozen=rp.load_csv('PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv');pending=pd.read_excel(OUT/'HUMAN_DECISIONS_PENDING.xlsx',keep_default_na=False)
 badids=rp.ids(audit)|rp.ids(pending);badtexts=rp.texts(audit)|rp.texts(pending)
 mask=pool.comment_id.isin(badids)|pool.text.map(rp.norm).isin(badtexts);removed=pool[mask].copy();pool=pool[~mask].copy()
 hmask=human.comment_id.isin(badids)|human.text.map(rp.norm).isin(badtexts);hremoved=human[hmask].copy();human=human[~hmask].copy()
 emask=elig.comment_id.isin(badids)|elig.text.map(rp.norm).isin(badtexts);eremoved=elig[emask].copy();elig=elig[~emask].copy()
 csv('pending_quarantined_from_final_human.csv',hremoved);csv('pending_quarantined_from_final_eligibility.csv',eremoved)
 assert not (rp.ids(human)&badids or rp.texts(human)&badtexts)
 pseudo=frozen[~frozen.comment_id.isin(badids)&~frozen.text.map(rp.norm).isin(badtexts)].copy();assert rp.ids(pseudo)<=rp.ids(pool)
 book('PENDING_HUMAN_DECISIONS.xlsx',{'pending':pending,'status':pd.DataFrame([{'decision':'no inference; conflicts/drafts/HS uncertainty withheld from supervised uses','audit150_policy':'all newly human-audited IDs/text withheld from pseudo; no audit labels added to training'}]),'pool_quarantine':removed})
 csv('final_training_human_frozen.csv',human);csv('final_training_eligibility_frozen.csv',elig);csv('frozen_pseudo_after_audit_holdout_REFERENCE.csv',pseudo);csv('final_training_pseudo_effective.csv',pseudo);csv('final_ablation_candidate_pool.csv',pool)
 return human,elig,pool,pseudo
def subset_scenarios(pool,lrpred,sgdpred,confidence,probexclude):
 base=pool[['comment_id','text','videoWebUrl']].copy();base['label']=lrpred
 agree=np.asarray(lrpred)==np.asarray(sgdpred);high=np.asarray(confidence)>=.60;eligible=np.asarray(probexclude)<.40
 sets={'A0':base.iloc[:0].copy(),'A1':base.copy(),'A2':base[agree].copy(),'A3':base[agree&high].copy(),'A4':base[agree&high&eligible].copy()}
 cur=sets['A4'];rng=np.random.default_rng(SEED);minor=min(int(cur.label.eq(y).sum()) for y in LABELS);indices=[]
 for y in LABELS:
  ix=np.flatnonzero(cur.label.eq(y).to_numpy());indices.extend(rng.choice(ix,size=minor,replace=False))
 sets['BALANCED']=cur.iloc[sorted(indices)].copy();sets['HIGH_CONFIDENCE']=base[agree&eligible&(np.asarray(confidence)>=.80)].copy()
 # Extra size-matched, original class mixture control for balanced-vs-quantity interpretation.
 if len(cur):sets['SIZE_MATCHED_CURRENT']=cur.sample(n=len(sets['BALANCED']),random_state=SEED).sort_index()
 else:sets['SIZE_MATCHED_CURRENT']=cur.copy()
 return sets

def helper_scenarios(train,elig,pool,export=False):
 lr,sgd=rt.models();em,_=rt.models();X=train.text.to_list();y=train.human_label.to_list();lr.fit(X,y);sgd.fit(X,y);em.fit(elig.text.to_list(),elig.eligibility.to_list());xp=pool.text.to_list();a=lr.predict(xp);b=sgd.predict(xp);confidence=np.minimum(lr.predict_proba(xp).max(axis=1),sgd.predict_proba(xp).max(axis=1));pe=em.predict_proba(xp)[:,list(em.classes_).index('EXCLUDE')]
 if export:
  trace=pool.copy();trace['pred_LR']=a;trace['pred_SGD']=b;trace['confidence_LR']=lr.predict_proba(xp).max(axis=1);trace['confidence_SGD']=sgd.predict_proba(xp).max(axis=1);trace['confidence_min']=confidence;trace['prob_EXCLUDE']=pe;trace['model_agreement']=a==b;trace['accepted_current']=(a==b)&(confidence>=.60)&(pe<.40);csv('final_helper_candidate_predictions_locked.csv',trace)
 return subset_scenarios(pool,a,b,confidence,pe)

CONDITIONS={'human_only':'A0','human_pseudo_current':'A4','human_pseudo_balanced':'BALANCED','human_pseudo_high_confidence':'HIGH_CONFIDENCE','human_pseudo_size_matched_current':'SIZE_MATCHED_CURRENT'}

def cv_experiments(human,elig,pool):
 cache=EVID/'cv_experiments_state.joblib';signature=hashlib.sha256(json.dumps(PLAN,sort_keys=True).encode()+human.to_csv(index=False).encode()+elig.to_csv(index=False).encode()+pool.to_csv(index=False).encode()).hexdigest()
 if cache.exists():
  c=joblib.load(cache)
  if c['signature']==signature:return c['results'],c['fold_counts'],c['full_sets']
 split=StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED);scenarios=['A0','A1','A2','A3','A4','BALANCED','HIGH_CONFIDENCE','SIZE_MATCHED_CURRENT'];preds={(s,a):np.empty(len(human),dtype=object) for s in scenarios for a in ['MNB','SVM','RF']};foldrows=[];details=[]
 for fold,(tr,va) in enumerate(split.split(human.text,human.human_label),1):
  train=human.iloc[tr];valid=human.iloc[va];vt=rp.texts(valid);vi=rp.ids(valid);ef=elig[~elig.comment_id.isin(vi)&~elig.text.map(rp.norm).isin(vt)]
  assert not(rp.ids(train)&vi or rp.texts(train)&vt or rp.ids(ef)&vi or rp.texts(ef)&vt)
  sets=helper_scenarios(train,ef,pool)
  print(f'CV fold {fold}: helper generated; fitting locked downstream models',flush=True)
  for scenario,ps in sets.items():
   X=pd.concat([train.text,ps.text],ignore_index=True).to_list();y=pd.concat([train.human_label,ps.label],ignore_index=True).to_list();n=len(ps);neg=int(ps.label.eq('NEGATIF').sum());pos=n-neg
   foldrows.append({'fold':fold,'scenario':scenario,'human_train':len(train),'human_validation':len(valid),'eligibility_train':len(ef),'pseudo_count':n,'pseudo_NEGATIF':neg,'pseudo_POSITIF':pos,'pseudo_NEG_proportion':neg/n if n else np.nan,'total_train':len(y),'train_NEGATIF':y.count('NEGATIF'),'train_POSITIF':y.count('POSITIF'),'training_IDs':';'.join(train.comment_id),'validation_IDs':';'.join(valid.comment_id),'pseudo_IDs':';'.join(ps.comment_id),'fold_local_helpers':True})
   for algo in ['MNB','SVM','RF']:
    m=make_model(algo);m.fit(X,y);p=m.predict(valid.text.to_list());preds[scenario,algo][va]=p;details.append({'fold':fold,'scenario':scenario,'algorithm':algo,**metric_row(valid.human_label,p)})
  print(f'CV fold {fold}/5 complete',flush=True)
 results=[]
 for (scenario,algo),p in preds.items():results.append({'scenario':scenario,'algorithm':algo,**metric_row(human.human_label,p),'evaluation':'pooled out-of-fold human validation predictions; pseudo generation fully fold-local'})
 prediction_rows=[]
 for (scenario,algo),p in preds.items():
  prediction_rows.extend({'comment_id':cid,'human_label':y,'prediction':z,'scenario':scenario,'algorithm':algo} for cid,y,z in zip(human.comment_id,human.human_label,p))
 csv('development_oof_predictions.csv',pd.DataFrame(prediction_rows));csv('development_fold_metrics.csv',pd.DataFrame(details))
 fullsets=helper_scenarios(human,elig,pool,export=True);payload={'signature':signature,'results':pd.DataFrame(results),'fold_counts':pd.DataFrame(foldrows),'full_sets':fullsets};joblib.dump(payload,cache)
 return payload['results'],payload['fold_counts'],fullsets


def train_and_evaluate(human,elig,pool,effective_pseudo,additional,fullsets):
 test=additional[additional.annotation_status.eq('VALID')].copy();binary=test[test.human_label.isin(LABELS)].copy();Xtest=test.text.to_list();yb=binary.human_label.to_numpy();validmask=test.human_label.isin(LABELS).to_numpy();predictions={};models={};trainrows=[];rows=[]
 modeldir=EVID/'locked_models';modeldir.mkdir(exist_ok=True)
 assert rp.ids(fullsets['A4'])==rp.ids(effective_pseudo),'Regenerated effective pseudo snapshot differs'
 for condition,scenario in CONDITIONS.items():
  ps=fullsets[scenario];X=pd.concat([human.text,ps.text],ignore_index=True).to_list();y=pd.concat([human.human_label,ps.label],ignore_index=True).to_list();n=len(y)
  for algo in ['MNB','SVM','RF']:
   name=f'{algo}_{condition}';print('Locked refit',name,'training',n,flush=True);model=make_model(algo);model.fit(X,y);models[name]=model;pred=model.predict(Xtest);predictions[name]=pred;joblib.dump(model,modeldir/(name+'.joblib'))
   rows.append({'model':name,'algorithm':algo,'condition':condition,'primary_model':condition in ['human_only','human_pseudo_current'],**metric_row(yb,pred[validmask])});trainrows.append({'model':name,'status':'RETRAINED_LOCKED_PARAMETERS','original_models':'10 source joblib artifacts retained; not reused because source training670/pseudo1451 differs from canonical and new human-audit quarantine','scenario':scenario,'total_training':n,'human_count':len(human),'pseudo_count':len(ps),'NEGATIF':y.count('NEGATIF'),'POSITIF':y.count('POSITIF'),'NEG_proportion':y.count('NEGATIF')/n,'POS_proportion':y.count('POSITIF')/n,'threshold':.80 if scenario=='HIGH_CONFIDENCE' else .60 if scenario!='A0' else None,'eligibility_threshold':.40 if scenario!='A0' else None,'config':json.dumps(model.get_params()['model'].get_params(),sort_keys=True),'tfidf':'lowercase=True,ngram_range=(1,2),min_df=2; fold-local in CV; train-only in final refit'})
 baseline=np.repeat('NEGATIF',len(test));predictions['Majority_NEGATIF']=baseline;rows.insert(0,{'model':'Majority_NEGATIF','algorithm':'Majority','condition':'always_NEGATIF','primary_model':True,**metric_row(yb,baseline[validmask])})
 result=pd.DataFrame(rows);provenance=pd.DataFrame(trainrows);pout=test[['test_id','comment_id','text','videoWebUrl','human_label_raw','human_label']].copy()
 for name,p in predictions.items():pout[name]=p
 csv('additional_test_predictions_locked.csv',pout);csv('locked_training_provenance.csv',provenance)
 cms=[]
 for name,p in predictions.items():
  cm=confusion_matrix(yb,p[validmask],labels=LABELS);draw_cm(cm,LABELS,LABELS,name+' | additional human-binary test',EVID/(name+'_confusion_matrix.png'))
  cms.extend({'model':name,'human':a,'prediction':b,'count':int(cm[i,j])} for i,a in enumerate(LABELS) for j,b in enumerate(LABELS))
 distribution=test.human_label.value_counts().reindex(ALL,fill_value=0).rename_axis('label').reset_index(name='count');distribution['fraction']=distribution['count']/len(test)
 book('additional_test_model_results.xlsx',{'binary_results':result,'distribution_all':distribution,'binary_test_support':pd.DataFrame([{'total_labeled':len(test),'binary_valid':len(binary),'EXCLUDE':int(test.human_label.eq('EXCLUDE').sum()),'unknown_or_missing_not_evaluated':len(additional)-len(test)}]),'model_provenance':provenance,'confusion_matrices':pd.DataFrame(cms),'per_comment_predictions':pout})
 distribution.to_excel(EVID/'additional_test_distribution.xlsx',index=False)
 fig,ax=plt.subplots(figsize=(7,5));bars=ax.bar(distribution.label,distribution['count'],color=['#496b9b','#64a084','#b4a083']);ax.bar_label(bars);ax.set(ylabel='Human annotations',title='Additional test: full human distribution');fig.tight_layout();fig.savefig(EVID/'additional_test_distribution.png',dpi=180);plt.close(fig)
 primary=result[result.primary_model].copy();primary.to_excel(EVID/'primary_all_model_results.xlsx',index=False);primary[primary.algorithm.eq('Majority')].to_excel(EVID/'majority_baseline.xlsx',index=False)
 fig,ax=plt.subplots(figsize=(9,5));xs=np.arange(3)
 for j,cond in enumerate(['human_only','human_pseudo_current']):
  vals=[float(result.loc[result.algorithm.eq(a)&result.condition.eq(cond),'Macro F1'].iloc[0]) for a in ['MNB','SVM','RF']];bars=ax.bar(xs+(j-.5)*.35,vals,.35,label=cond)
  for bar,v in zip(bars,vals):ax.text(bar.get_x()+bar.get_width()/2,v+.012,f'{v:.3f}',ha='center')
 ax.set_xticks(xs,['MNB','SVM','RF']);ax.set(ylim=(0,1),ylabel='Macro F1',title='Additional test: locked human-only vs human+pseudo');ax.legend();fig.tight_layout();fig.savefig(EVID/'paired_human_vs_pseudo.png',dpi=180);plt.close(fig)
 return test,binary,result,provenance,predictions,models


def confusion_metrics_from_counts(tn,fp,fn,tp):
 n=tn+fp+fn+tp;neg=tn+fp;pos=tp+fn
 with np.errstate(divide='ignore',invalid='ignore'):
  accuracy=(tn+tp)/n;balanced=.5*(tn/neg+tp/pos);fneg=np.divide(2*tn,2*tn+fp+fn,out=np.zeros_like(tn,dtype=float),where=(2*tn+fp+fn)!=0);fpos=np.divide(2*tp,2*tp+fp+fn,out=np.zeros_like(tp,dtype=float),where=(2*tp+fp+fn)!=0)
 return {'Accuracy':accuracy,'Balanced Accuracy':balanced,'Macro F1':.5*(fneg+fpos)}

def bootstrap_and_paired(test,binary,results,predictions):
 B=PLAN['bootstrap_replicates'];rng=np.random.default_rng(SEED);mask=test.human_label.isin(LABELS).to_numpy();y=binary.human_label.eq('POSITIF').to_numpy();n=len(y);idx=rng.integers(0,n,size=(B,n));yb=y[idx];rows=[];boot={};clusterboot={};point={r['model']:r for r in results.to_dict('records')};clusters=binary.videoWebUrl.to_numpy();groups=np.unique(clusters);gidx=np.array([list(groups).index(g) for g in clusters]);drawg=rng.integers(0,len(groups),size=(B,len(groups)));weights=np.stack([(drawg==i).sum(axis=1) for i in range(len(groups))],axis=1)
 for name,allp in predictions.items():
  p=(np.asarray(allp)[mask]=='POSITIF');pb=p[idx];tn=((~yb)&(~pb)).sum(axis=1);fp=((~yb)&pb).sum(axis=1);fn=(yb&(~pb)).sum(axis=1);tp=(yb&pb).sum(axis=1);draws=confusion_metrics_from_counts(tn,fp,fn,tp);boot[name]=draws
  cells=np.stack([np.bincount(gidx,weights=v,minlength=len(groups)) for v in [(~y)&(~p),(~y)&p,y&(~p),y&p]],axis=1);gc=weights@cells;gdraws=confusion_metrics_from_counts(gc[:,0],gc[:,1],gc[:,2],gc[:,3]);clusterboot[name]=gdraws
  for metric,values in draws.items():
   lo,hi=np.nanquantile(values,[.025,.975]);rows.append({'model':name,'metric':metric,'estimate':point[name][metric],'CI95_low':lo,'CI95_high':hi,'unit':'comment_IID_assumption','replicates':B,'valid_replicates':int(np.isfinite(values).sum()),'seed':SEED,'method':'percentile bootstrap; common paired resamples for all models'})
   gl,gh=np.nanquantile(gdraws[metric],[.025,.975]);rows.append({'model':name,'metric':metric,'estimate':point[name][metric],'CI95_low':gl,'CI95_high':gh,'unit':'video_cluster_sensitivity','clusters':len(groups),'replicates':B,'valid_replicates':int(np.isfinite(gdraws[metric]).sum()),'seed':SEED,'method':'resample source videos with replacement; few clusters limits precision'})
 ci=pd.DataFrame(rows);book('bootstrap_confidence_intervals.xlsx',{'comment_bootstrap':ci[ci.unit.eq('comment_IID_assumption')],'video_cluster_sensitivity':ci[ci.unit.eq('video_cluster_sensitivity')]})
 pairs=[(f'{a}_human_only',f'{a}_human_pseudo_current','predefined_within_algorithm') for a in ['MNB','SVM','RF']];rank=results[results.primary_model].sort_values(['Macro F1','model'],ascending=[False,True]);pairs.append((rank.iloc[0].model,rank.iloc[1].model,'posthoc_top_two_primary_MacroF1_not_deployment_selection'));allrank=results.sort_values(['Macro F1','model'],ascending=[False,True]);pairs.append((allrank.iloc[0].model,allrank.iloc[1].model,'posthoc_top_two_ALL_locked_conditions_not_deployment_selection'));mc=[];deltas=[]
 for a,b,reason in pairs:
  pa=np.asarray(predictions[a])[mask];pb=np.asarray(predictions[b])[mask];truth=binary.human_label.to_numpy();ca=pa==truth;cb=pb==truth;nb=int((ca&~cb).sum());nc=int((~ca&cb).sum());discord=nb+nc;pval=binomtest(nb,discord,.5).pvalue if discord else 1.
  mc.append({'model_A':a,'model_B':b,'pair_basis':reason,'b_A_correct_B_wrong':nb,'c_A_wrong_B_correct':nc,'discordant':discord,'statistic_exact_min_b_c':min(nb,nc),'chi_square_continuity_corrected_reference':max(0,abs(nb-nc)-1)**2/discord if discord else 0,'p_value':pval,'method':'exact two-sided conditional binomial McNemar','target':'paired correctness/accuracy; not a direct Macro F1 test','independence_limitation':'shared video clusters and few discordants; exact test handles small discordants, not within-video dependence'})
  for metric in ['Accuracy','Balanced Accuracy','Macro F1']:
   v=boot[b][metric]-boot[a][metric];lo,hi=np.nanquantile(v,[.025,.975]);deltas.append({'model_A':a,'model_B':b,'metric':metric,'difference_B_minus_A':point[b][metric]-point[a][metric],'CI95_low':lo,'CI95_high':hi,'method':'paired comment bootstrap; exploratory, shared-video dependence remains','unit':'comment'})
   gv=clusterboot[b][metric]-clusterboot[a][metric];gl,gh=np.nanquantile(gv,[.025,.975]);deltas.append({'model_A':a,'model_B':b,'metric':metric,'difference_B_minus_A':point[b][metric]-point[a][metric],'CI95_low':gl,'CI95_high':gh,'method':'paired source-video cluster bootstrap sensitivity; few clusters','unit':'video_cluster'})
 mc=pd.DataFrame(mc)
 # Three a priori augmentation contrasts form one confirmatory family.
 # Highest-vs-second is selected after observing results: adjust against all21 primary pairs.
 import itertools
 universe=[]
 names=list(results[results.primary_model].model)
 for a,b in itertools.combinations(names,2):
  ca=np.asarray(predictions[a])[mask]==binary.human_label.to_numpy();cb=np.asarray(predictions[b])[mask]==binary.human_label.to_numpy();nb=int((ca&~cb).sum());nc=int((~ca&cb).sum());p=binomtest(nb,nb+nc,.5).pvalue if nb+nc else 1.
  universe.append({'model_A':a,'model_B':b,'b':nb,'c':nc,'p_value':p})
 universe=pd.DataFrame(universe);universe['p_Holm_all21_primary_pairs']=holm(universe.p_value)
 mc['p_Holm']=np.nan;mc.loc[:2,'p_Holm']=holm(mc.loc[:2,'p_value']);topset={mc.loc[3,'model_A'],mc.loc[3,'model_B']};top=universe[[{a,b}==topset for a,b in zip(universe.model_A,universe.model_B)]].iloc[0];mc.loc[3,'p_Holm']=top['p_Holm_all21_primary_pairs'];
 alluniverse=[]
 for a,b in itertools.combinations(list(results.model),2):
  ca=np.asarray(predictions[a])[mask]==binary.human_label.to_numpy();cb=np.asarray(predictions[b])[mask]==binary.human_label.to_numpy();nb=int((ca&~cb).sum());nc=int((~ca&cb).sum());p=binomtest(nb,nb+nc,.5).pvalue if nb+nc else 1.;alluniverse.append({'model_A':a,'model_B':b,'b':nb,'c':nc,'p_value':p})
 alluniverse=pd.DataFrame(alluniverse);alluniverse['p_Holm_all120_locked_pairs']=holm(alluniverse.p_value);topset={mc.loc[4,'model_A'],mc.loc[4,'model_B']};top=alluniverse[[{a,b}==topset for a,b in zip(alluniverse.model_A,alluniverse.model_B)]].iloc[0];mc.loc[4,'p_Holm']=top['p_Holm_all120_locked_pairs']
 mc['multiplicity_family']=['3 a priori within-algorithm contrasts']*3+['all21 primary model pairs for posthoc selected top-two contrast','all120 pairs across16 locked conditions, posthoc'];mc['interpretation']=np.where(mc.p_Holm<.05,'Evidence of different paired accuracy error rates under comment independence after family correction; no causal/general superiority claim','No sufficient evidence of different paired accuracy error rates after family correction; does not establish equivalence')
 book('mcnemar_results.xlsx',{'exact_McNemar':mc,'paired_bootstrap_differences':pd.DataFrame(deltas),'posthoc_all21_family':universe,'posthoc_all120_family':alluniverse})
 return ci,mc,pd.DataFrame(deltas)
def end_to_end(test,predictions,elig):
 em,_=rt.models();em.fit(elig.text.to_list(),elig.eligibility.to_list());pe=em.predict_proba(test.text.to_list())[:,list(em.classes_).index('EXCLUDE')];ep=np.where(pe>=.40,'EXCLUDE','VALID');truth=np.where(test.human_label.eq('EXCLUDE'),'EXCLUDE','VALID');pr,rc,f,s=precision_recall_fscore_support(truth,ep,labels=['EXCLUDE','VALID'],zero_division=0);cm=confusion_matrix(truth,ep,labels=['VALID','EXCLUDE']);accepted=ep=='VALID';valid=test.human_label.isin(LABELS).to_numpy();acceptedvalid=accepted&valid
 row={'threshold_frozen':.40,'n_all':len(test),'precision_EXCLUDE':pr[0],'recall_EXCLUDE':rc[0],'F1_EXCLUDE':f[0],'precision_VALID':pr[1],'recall_VALID':rc[1],'F1_VALID':f[1],'coverage':accepted.mean(),'rejection_rate':(~accepted).mean(),'VALID_wrongly_rejected':int(cm[0,1]),'EXCLUDE_wrongly_accepted':int(cm[1,0]),'accepted_human_VALID':int(acceptedvalid.sum()),'accepted_all':int(accepted.sum())};results=[];cmrows=[];pout=test[['test_id','comment_id','human_label']].copy();pout['prob_EXCLUDE']=pe;pout['eligibility_pred']=ep
 primary=[n for n in predictions if n=='Majority_NEGATIF' or n.endswith('human_only') or n.endswith('human_pseudo_current')];fig,axes=plt.subplots(2,4,figsize=(20,10));axes=axes.ravel()
 for name,p in predictions.items():
  end=np.where(accepted,np.asarray(p),'EXCLUDE');ecm=confusion_matrix(test.human_label,end,labels=ALL);good=end==test.human_label.to_numpy();results.append({'model':name,'accepted_human_VALID':int(acceptedvalid.sum()),**{'accepted_valid_'+k:v for k,v in metric_row(test.loc[acceptedvalid,'human_label'],np.asarray(p)[acceptedvalid]).items()},'end_to_end_correct_count':int(good.sum()),'end_to_end_all_count':len(test),'end_to_end_accuracy_all':good.mean(),'end_to_end_MacroF1_3outcomes':f1_score(test.human_label,end,labels=ALL,average='macro',zero_division=0),'note':'EXCLUDE here is pipeline reject output, not a main sentiment training class'});pout[name]=end
  cmrows.extend({'model':name,'human':a,'output':b,'count':int(ecm[i,j])} for i,a in enumerate(ALL) for j,b in enumerate(ALL))
  if name in primary:
   ax=axes[primary.index(name)];ax.imshow(ecm,cmap='Blues');ax.set_xticks(range(3),['NEG','POS','EXC']);ax.set_yticks(range(3),['NEG','POS','EXC']);ax.set_title(name,fontsize=9);ax.set_xlabel('Output');ax.set_ylabel('Human')
   for (i,j),v in np.ndenumerate(ecm):ax.text(j,i,str(v),ha='center',va='center',fontsize=11)
 for ax in axes[len(primary):]:ax.axis('off')
 fig.suptitle('Additional full test: frozen eligibility + sentiment (EXCLUDE = rejection)');fig.tight_layout();fig.savefig(OUT/'end_to_end_confusion_matrix.png',dpi=180);plt.close(fig)
 book('end_to_end_evaluation.xlsx',{'eligibility':pd.DataFrame([row]),'accepted_sentiment_and_E2E':pd.DataFrame(results),'all_confusions':pd.DataFrame(cmrows),'per_comment_pipeline':pout,'eligibility_confusion':pd.DataFrame(cm,index=['human_VALID','human_EXCLUDE'],columns=['pred_VALID','pred_EXCLUDE']).reset_index()})
 joblib.dump(em,EVID/'locked_models/eligibility_LR_frozen.joblib');return pd.DataFrame([row]),pd.DataFrame(results)


def ablation_and_quantity(cv,foldcounts,fullsets,human,results):
 classes=[]
 for sc,ps in fullsets.items():
  vals=pd.concat([human.human_label,ps.label],ignore_index=True);n=len(ps);classes.append({'scenario':sc,'pseudo_count_full_fit':n,'pseudo_NEGATIF':int(ps.label.eq('NEGATIF').sum()),'pseudo_POSITIF':int(ps.label.eq('POSITIF').sum()),'pseudo_NEG_fraction':float(ps.label.eq('NEGATIF').mean()) if n else np.nan,'total_training_full_fit':len(vals),'training_NEGATIF':int(vals.eq('NEGATIF').sum()),'training_POSITIF':int(vals.eq('POSITIF').sum()),'training_NEG_fraction':float(vals.eq('NEGATIF').mean()),'training_POS_fraction':float(vals.eq('POSITIF').mean()),'confidence_threshold':.8 if sc=='HIGH_CONFIDENCE' else .6 if sc in ['A3','A4','BALANCED','SIZE_MATCHED_CURRENT'] else None,'eligibility_threshold':.4 if sc in ['A4','HIGH_CONFIDENCE','BALANCED','SIZE_MATCHED_CURRENT'] else None,'audit_quality':'No condition-specific human quality estimates; final audit belongs to the pre-quarantine frozen A4 artifact, not fold-local variants'})
 classes=pd.DataFrame(classes);pivot=cv.pivot(index='scenario',columns='algorithm',values='Macro F1').add_prefix('OOF_MacroF1_').reset_index();ab=classes.merge(pivot,on='scenario');book('ablation_results.xlsx',{'A0_A1_A2_A3_A4':ab[ab.scenario.isin(['A0','A1','A2','A3','A4'])],'pooled_OOF_metrics':cv,'fold_local_counts':foldcounts,'methods':pd.DataFrame([{'method':'5-fold stratified OOF humans; eligibility/helper models and all TF-IDF fit inside each training fold; no original or additional test used','A1':'LR labels for every eligible candidate-pool row; no eligibility/agreement/confidence filtering','A2':'LR/SGD agreement, without eligibility or confidence requirement','A3':'agreement and min confidence>=.60; no eligibility','A4':'P(EXCLUDE)<.40 plus agreement plus min confidence>=.60','parameters':'locked source notebook parameters; no CV-driven retuning','count_note':'summary counts come from full human-only helper fit, not from any single CV fold; fold counts separately recorded'}])})
 fig,ax=plt.subplots(figsize=(10,5));scs=['A0','A1','A2','A3','A4'];x=np.arange(5)
 for i,a in enumerate(['MNB','SVM','RF']):
  v=[cv.loc[cv.scenario.eq(s)&cv.algorithm.eq(a),'Macro F1'].iloc[0] for s in scs];ax.bar(x+(i-1)*.25,v,.25,label=a)
 ax.set_xticks(x,scs);ax.set(ylim=(0,1),ylabel='Pooled human OOF Macro F1',title='Fold-local pseudo generation; locked downstream configurations');ax.legend();fig.tight_layout();fig.savefig(OUT/'ablation_macro_f1.png',dpi=180);plt.close(fig)
 q=[]
 for condition,scenario in CONDITIONS.items():
  base=classes[classes.scenario.eq(scenario)].iloc[0].to_dict()
  for algo in ['MNB','SVM','RF']:
   cvrow=cv[cv.scenario.eq(scenario)&cv.algorithm.eq(algo)].iloc[0];testrow=results[results.condition.eq(condition)&results.algorithm.eq(algo)].iloc[0]
   q.append({'condition':condition,'algorithm':algo,**base,'CV_MacroF1':cvrow['Macro F1'],'additional_test_MacroF1':testrow['Macro F1'],'additional_test_Accuracy':testrow['Accuracy'],'additional_test_BalancedAccuracy':testrow['Balanced Accuracy'],'additional_test_use':'evaluation only; no condition selected or tuned from this result'})
 q=pd.DataFrame(q);book('pseudo_quantity_quality_imbalance_analysis.xlsx',{'conditions':q,'full_fit_class_counts':classes,'CV_all_scenarios':cv,'fold_counts':foldcounts,'interpretation_constraints':pd.DataFrame([{'note':'Balanced pseudo downsampled to min(class size) per pseudo class with seed42; high confidence>=.80 fixed before test. Size-matched unbalanced control added to partially separate size from class mix. Conditions remain observational; pseudo confidence not verified quality; no causal attribution.'}])})
 return ab,q


def error_analysis(test,predictions):
 valid=test.human_label.isin(LABELS).to_numpy();rows=[];primary=[n for n in predictions if n=='Majority_NEGATIF' or n.endswith('human_only') or n.endswith('human_pseudo_current')]
 for name in primary:
  for r,p in zip(test.to_dict('records'),predictions[name]):
   if r['human_label'] not in LABELS:continue
   text=re.sub(r'https?://\S+','[URL]',str(r['text']));text=re.sub(r'@[^\s,;]+','[USER]',text);text=re.sub(r'\b\d{10,}\b','[ID]',text);low=text.lower();tokens=re.findall(r'\w+',low);cats=[];notes=[]
   if len(tokens)<=3:cats.append('sangat pendek');notes.append('Sedikit token membatasi informasi lexical.')
   if re.search(r'\b(tidak|tak|gak|nggak|enggak|ga|gk|bukan|jangan|belum)\b',low):cats.append('negasi');notes.append('Ada penanda negasi; scope/target negasi memerlukan pembacaan konteks.')
   if re.search(r'\b(yg|gk|ga|gak|nggak|klo|kalo|banget|bgt|aja|udah|udh|knp|wkwk|emang|gitu|dah|sampe|org|gmn)\b',low):cats.append('slang/bahasa tidak baku');notes.append('Variasi ejaan atau slang dapat memecah fitur TF-IDF.')
   if re.search(r'wkwk|haha|😂|🤣|ironi|sarkas',low):cats.append('sarkasme/ironi (indikasi, perlu review)');notes.append('Penanda tawa/ironi adalah petunjuk, bukan bukti sarkasme; verifikasi manusia diperlukan.')
   if re.search(r'\b(tapi|namun|padahal|meskipun)\b',low) and re.search(r'bagus|baik|bantu|setuju|dukung',low) and re.search(r'buruk|racun|basi|salah|korup|gagal|tidak',low):cats.append('mixed sentiment (indikasi)');notes.append('Ada evaluasi berlawanan dan penghubung kontras; target/dominansi perlu ditinjau.')
   if len(tokens)<=8 and re.search(r'\b(ini|itu|dia|gitu|begini|bapak|pak|bu|setuju)\b',low) and 'mbg' not in low:cats.append('bergantung pada konteks video (indikasi)');notes.append('Rujukan deiktik/target tidak eksplisit dalam teks pendek; konteks video mungkin diperlukan.')
   if not cats:cats=['ambiguity lain / perlu telaah manusia'];notes=['Pola sederhana tidak menjelaskan prediksi; tidak diberikan penjelasan kausal atau kategori semantik pasti.']
   correct=p==r['human_label'];rows.append({'anonymized_id':'ERR_'+hashlib.sha256(('final_error_v2'+r['comment_id']).encode()).hexdigest()[:12],'text':text,'human_label':r['human_label'],'prediction':p,'model':name,'correct_or_error':'CORRECT' if correct else 'ERROR','error_category':'; '.join(cats),'interpretation':' '.join(notes),'category_status':'Preliminary transparent lexical coding; semantic categories need human confirmation; no human label changed'})
 df=pd.DataFrame(rows);errors=df[df.correct_or_error.eq('ERROR')].copy();summary=errors.groupby(['model','error_category']).size().reset_index(name='error_count')
 pipeline=pd.read_excel(OUT/'end_to_end_evaluation.xlsx',sheet_name='per_comment_pipeline',keep_default_na=False);records=[];eligerrors=[];categorymap=df.drop_duplicates('anonymized_id').set_index('anonymized_id').to_dict('index')
 for r in test.to_dict('records'):
  anon='ERR_'+hashlib.sha256(('final_error_v2'+r['comment_id']).encode()).hexdigest()[:12];text=re.sub(r'https?://\S+','[URL]',str(r['text']));text=re.sub(r'@[^\s,;]+','[USER]',text);text=re.sub(r'\b\d{10,}\b','[ID]',text);prow=pipeline[pipeline.comment_id.eq(r['comment_id'])].iloc[0];cat=categorymap.get(anon,{}).get('error_category','ambiguity eligibility / perlu konteks');interpret=categorymap.get(anon,{}).get('interpretation','Komentar berstatus human EXCLUDE; penerimaan sebagai VALID tidak membuktikan polaritas dapat ditentukan. Konteks/eligibility perlu telaah manusia.')
  humanelig='EXCLUDE' if r['human_label']=='EXCLUDE' else 'VALID'
  if humanelig!=prow.eligibility_pred:eligerrors.append({'anonymized_id':anon,'text':text,'human_label':r['human_label'],'human_eligibility':humanelig,'prediction':prow.eligibility_pred,'model':'eligibility_LR','correct_or_error':'ERROR','error_category':cat,'interpretation':interpret})
  for name in primary:
   if r['human_label']!=prow[name]:records.append({'anonymized_id':anon,'text':text,'human_label':r['human_label'],'prediction':prow[name],'model':'PIPELINE_'+name,'correct_or_error':'ERROR','error_category':cat,'interpretation':interpret,'error_stage':'eligibility rejection/acceptance' if humanelig!=prow.eligibility_pred else 'sentiment on accepted VALID'})
 book('error_analysis.xlsx',{'errors':errors,'all_binary_records_anonymized':df,'category_summary':summary,'eligibility_errors':pd.DataFrame(eligerrors),'pipeline_errors_full_test':pd.DataFrame(records),'limitations':pd.DataFrame([{'note':'Categories overlap and are preliminary; semantic categories need human review. Separate binary, eligibility and full-pipeline sheets prevent treating EXCLUDE as a main sentiment class. Mentions, URLs and long IDs redacted; no source username/userID or comment_id exported.'}])});return errors,summary


def original_test_reference():
 original=pd.read_csv('dataset/HASIL_FINAL_6_SKENARIO_NB_SVM_RF.csv',keep_default_na=False);current=rp.source_sheet('dataset/uji_akhir_100_FINAL.xlsx');additional=pd.read_excel(OUT/'FINAL_TEST_ADDITIONAL_BLIND.xlsx',keep_default_na=False);mapped=additional.label_final_manusia.astype(str).str.strip().str.lower().map(PLAN['label_mapping_authorized_by_user']);distribution=pd.DataFrame([{'test':'Original locked/current final test','n_all':len(current),'NEGATIF':int(current.label_final_manusia.str.upper().eq('NEGATIF').sum()),'POSITIF':int(current.label_final_manusia.str.upper().eq('POSITIF').sum()),'EXCLUDE':int(current.label_final_manusia.str.upper().eq('EXCLUDE').sum()),'n_binary':62,'model_results':'saved original model results preserved; training670 and pseudo1451; not recomputed or pooled'},{'test':'Additional independent candidate test, human-annotated','n_all':len(additional),'NEGATIF':int(mapped.eq('NEGATIF').sum()),'POSITIF':int(mapped.eq('POSITIF').sum()),'EXCLUDE':int(mapped.eq('EXCLUDE').sum()),'n_binary':int(mapped.isin(LABELS).sum()),'model_results':'retrained locked configurations on revised human/pseudo with audit holdout; evaluate separately'}])
 book('original_vs_additional_test.xlsx',{'test_definitions':distribution,'original_saved_results':original});return distribution,original


def run_core():
 if (OUT/'PENDING_HUMAN_DECISIONS_APPLIED.xlsx').exists():
  raise RuntimeError('Human adjudications have been applied. Use pending_freeze.py and the final freeze notebook; legacy preparation must not overwrite human workbooks.')
 tables,validation,needs=validate_annotations();quality,qualityci,qualitytests=quality_audit(tables['pseudo_audit']);human,elig,pool,pseudo=training_inputs(tables['pseudo_audit']);cv,foldcounts,fullsets=cv_experiments(human,elig,pool);pseudo=fullsets['A4'].rename(columns={'label':'pseudo_label'}).copy();csv('final_training_pseudo_effective.csv',pseudo);test,binary,results,provenance,predictions,models=train_and_evaluate(human,elig,pool,pseudo,tables['additional_test'],fullsets);ci,mc,deltas=bootstrap_and_paired(test,binary,results,predictions);er,e2e=end_to_end(test,predictions,elig);ab,q=ablation_and_quantity(cv,foldcounts,fullsets,human,results);errors,errorcounts=error_analysis(test,predictions);definitions,original=original_test_reference()
 state={'validation':validation,'needs':needs,'quality':quality,'quality_ci':qualityci,'quality_tests':qualitytests,'human':human,'elig':elig,'pool':pool,'pseudo':pseudo,'cv':cv,'foldcounts':foldcounts,'fullsets':fullsets,'test':test,'binary':binary,'results':results,'provenance':provenance,'predictions':predictions,'ci':ci,'mcnemar':mc,'paired_deltas':deltas,'eligibility_test':er,'end_to_end':e2e,'ablation':ab,'quantity':q,'errors':errors,'errorcounts':errorcounts,'test_definitions':definitions,'original_results':original}
 joblib.dump(state,EVID/'final_analysis_state.joblib');print('All core final analyses exported',flush=True);return state

if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf-8');run_core()
