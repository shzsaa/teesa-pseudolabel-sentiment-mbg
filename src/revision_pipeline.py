"""Reusable revision functions. All writes confined to revision_v2_local."""
from pathlib import Path
import re,json,csv,random,hashlib,collections
import numpy as np
import pandas as pd
OUT=Path('revision_v2_local')
def norm(t):return re.sub(r'[^\w\s]','',re.sub(r'\s+',' ',str(t).lower().strip()))
def load_csv(name):return pd.read_csv(OUT/name,keep_default_na=False)
def ids(df):return set(df.comment_id.astype(str)) if 'comment_id' in df else set()
def texts(df):return set(df.text.map(norm)) if 'text' in df else set()
def source_sheet(path,sheet=0):
 from openpyxl import load_workbook
 wb=load_workbook(path,read_only=True,data_only=True);ws=wb.worksheets[sheet] if isinstance(sheet,int) else wb[sheet];rows=list(ws.values);wb.close()
 h=next(i for i,r in enumerate(rows[:15]) if 'comment_id' in r);cols=list(rows[h]);data=pd.DataFrame(rows[h+1:],columns=cols);return data.dropna(subset=['comment_id']).fillna('')
def reconstruct_canonical():
 master=pd.read_csv('dataset/dataset_mbg_master_setelah_hs.csv',keep_default_na=False)
 pilot=source_sheet('dataset/pilot_anotasi_200_final.xlsx','Pilot Final');batch1=source_sheet('dataset/batch_assisted_01_200.xlsx');a16=source_sheet('dataset/audit_16_komentar.xlsx');batch2=pd.read_csv('dataset/batch2_anotasi_terverifikasi.csv',keep_default_na=False);audit=source_sheet('dataset/audit_pseudolabel_100_BLIND.xlsx');target=source_sheet('dataset/targeted_annotation_150_BLIND.xlsx');am=dict(zip(a16.comment_id,a16.label_setelah_audit))
 parts=[]
 for name,df,col in [('pilot_final',pilot,'label_final'),('batch1_audited',batch1,'label_final_manusia'),('batch2_verified',batch2,'label_final_manusia'),('audit100',audit,'label_final_manusia'),('targeted150',target,'label_final_manusia')]:
  df=df.copy();df['human_label']=df[col].astype(str).str.strip().str.upper().replace({'E':'EXCLUDE'})
  if name=='batch1_audited':df['human_label']=df.comment_id.map(am).fillna(df.human_label).astype(str).str.strip().str.upper()
  df['source']=name;parts.append(df[df.human_label.isin(['POSITIF','NEGATIF','EXCLUDE'])][['comment_id','text','videoWebUrl','human_label','source']])
 records=pd.concat(parts,ignore_index=True);records['text_norm']=records.text.map(norm);records['eligibility']=np.where(records.human_label.eq('EXCLUDE'),'EXCLUDE','VALID');badids=set(records.groupby('comment_id').human_label.nunique().loc[lambda x:x>1].index);human=records[~records.comment_id.isin(badids)].drop_duplicates('comment_id')
 old=source_sheet('dataset/uji_akhir_100_anotasi.xlsx');current=source_sheet('dataset/uji_akhir_100_FINAL.xlsx');testids=ids(old)|ids(current);testtexts=texts(old)|texts(current);hsids=set(master.loc[master.hasil_hs.eq('HATE SPEECH')|master.label_final.eq('HATE SPEECH'),'comment_id']);base=human[~human.comment_id.isin(testids|hsids)&~human.text_norm.isin(testtexts)]
 badelig=set(base.groupby('text_norm').eligibility.nunique().loc[lambda x:x>1].index);elig=base[~base.text_norm.isin(badelig)&base.text_norm.ne('')].drop_duplicates('text_norm');polar=base[base.human_label.ne('EXCLUDE')];badpol=set(polar.groupby('text_norm').human_label.nunique().loc[lambda x:x>1].index);polar=polar[~polar.text_norm.isin(badpol|badelig)&polar.text_norm.ne('')].drop_duplicates('text_norm')
 # Conflicts are discovered before retired-test quarantine in the completed audit.
 # The retired matching comment was not a conflict member; outputs must agree exactly.
 assert ids(elig)==ids(load_csv('canonical_eligibility.csv'))
 assert ids(polar)==ids(load_csv('canonical_polarity_training.csv'))
 return master,records,human,elig,polar

def reliability():
 from sklearn.metrics import cohen_kappa_score
 p=source_sheet('dataset/pilot_anotasi_200_final.xlsx','Pilot Final');a=p['Anotator 1'].str.strip().str.upper();b=p['Anotator 2'].str.strip().str.upper();return {'n':len(p),'agreement':float((a==b).mean()),'cohen_kappa':float(cohen_kappa_score(a,b))}

def blind_audit(selected):
 path=OUT/'AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx'
 if path.exists():
  prior=pd.read_excel(path,keep_default_na=False)
  if prior.label_final_manusia.astype(str).str.strip().ne('').any() or prior.catatan_anotator.astype(str).str.strip().ne('').any():raise RuntimeError('Manual annotation present; refusing to overwrite blind workbook')
 df=pd.DataFrame(selected);rng=random.Random(42);rows=[]
 for y,n in [('NEGATIF',100),('POSITIF',50)]:
  group=sorted(df[df.pseudo_label.eq(y)].to_dict('records'),key=lambda r:r['comment_id']);rows.extend(rng.sample(group,min(n,len(group))))
 rng.shuffle(rows)
 blind=pd.DataFrame([{'audit_id':f'AUD{i:03d}','comment_id':r['comment_id'],'text':r['text'],'videoWebUrl':r.get('videoWebUrl',''),'label_final_manusia':'','catatan_anotator':''} for i,r in enumerate(rows,1)])
 blind.to_excel(path,index=False,sheet_name='BLIND');pd.DataFrame([dict(r,audit_id=f'AUD{i:03d}') for i,r in enumerate(rows,1)]).to_csv(OUT/'AUDIT_PSEUDOLABEL_FINAL_150_KEY.csv',index=False,encoding='utf-8-sig');return blind

def grams(t):
 t=norm(t);return {t[i:i+3] for i in range(max(1,len(t)-2))}
def near_pairs(a,b,an,bn,threshold=.65):
 ag=[grams(t) for t in a.text];idx=collections.defaultdict(set);rows=[];aa=a.to_dict('records')
 for i,g in enumerate(ag):
  for t in g:idx[t].add(i)
 for rb in b.to_dict('records'):
  g=grams(rb['text']);cs=collections.Counter(i for t in g for i in idx.get(t,()))
  for i,c in cs.items():
   ra=aa[i];score=c/(len(g)+len(ag[i])-c)
   if score>=threshold and norm(ra['text'])!=norm(rb['text']):rows.append({'ID_A':ra['comment_id'],'ID_B':rb['comment_id'],'subset_A':an,'subset_B':bn,'text_A':ra['text'],'text_B':rb['text'],'normalized_text_A':norm(ra['text']),'normalized_text_B':norm(rb['text']),'similarity_score':score,'metric':'character_trigram_Jaccard','source_video_A':ra.get('videoWebUrl',''),'source_video_B':rb.get('videoWebUrl',''),'human_review_decision':''})
 return rows

def independent_test_validation():
 test=pd.read_excel(OUT/'FINAL_TEST_ADDITIONAL_BLIND.xlsx',keep_default_na=False);human=load_csv('canonical_human.csv');draft=load_csv('draft_records_NOT_FINAL.csv');audit=pd.read_excel(OUT/'AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx',keep_default_na=False);prior=pd.concat([pd.read_csv('dataset/'+n,keep_default_na=False) for n in ['pseudolabel_TERPILIH_threshold060.csv','pseudolabel_TERPILIH_060_CLEAN.csv','pseudolabel_kandidat_train_SETELAH_AUDIT_HOLDOUT.csv','PSEUDOLABEL_FINAL_SELECTED.csv']]);old=source_sheet('dataset/uji_akhir_100_anotasi.xlsx');cur=source_sheet('dataset/uji_akhir_100_FINAL.xlsx');newpseudo=load_csv('PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv');dev=pd.read_csv('dataset/development_human_clean_92.csv',keep_default_na=False)
 checks=[]
 for name,df in [('human',human),('draft',draft),('all_prior_pseudo_selected',prior),('old_test',old),('current_test',cur),('new_pseudo',newpseudo),('pseudo_audit',audit),('historical_dev',dev)]:
  ni=len(ids(test)&ids(df));nt=len(texts(test)&texts(df));checks.append({'subset':name,'ID_overlap':ni,'normalized_text_overlap':nt});assert ni==nt==0
 assert test.comment_id.is_unique and test.text.map(norm).is_unique
 return test,pd.DataFrame(checks)
def reconstruct_pool():
 master,hr,human,e,p=reconstruct_canonical();draft=load_csv('draft_records_NOT_FINAL.csv');old=source_sheet('dataset/uji_akhir_100_anotasi.xlsx');current=source_sheet('dataset/uji_akhir_100_FINAL.xlsx');rules=[('human_final_ID',lambda d:d.comment_id.isin(ids(hr))),('human_final_normalized_text',lambda d:d.text.map(norm).isin(texts(hr))),('draft_ID_quarantine',lambda d:d.comment_id.isin(ids(draft))),('draft_text_quarantine',lambda d:d.text.map(norm).isin(texts(draft))),('old_or_current_test_ID',lambda d:d.comment_id.isin(ids(old)|ids(current))),('old_or_current_test_text',lambda d:d.text.map(norm).isin(texts(old)|texts(current))),('confirmed_HS',lambda d:d.hasil_hs.eq('HATE SPEECH')|d.label_final.eq('HATE SPEECH')),('internal_exact_normalized_duplicates',lambda d:d.text.map(norm).duplicated()|d.text.map(norm).eq(''))];stages=[];pool=master.copy()
 for name,rule in rules:
  mask=rule(pool);stages.append({'stage':name,'before':len(pool),'removed':int(mask.sum()),'remaining':len(pool)-int(mask.sum())});pool=pool[~mask].copy()
 assert ids(pool)==ids(load_csv('pseudolabel_pool_clean.csv'))
 return pool,pd.DataFrame(stages)

def reproduce_independent_sampling():
 master,hr,human,e,p=reconstruct_canonical();draft=load_csv('draft_records_NOT_FINAL.csv');old=source_sheet('dataset/uji_akhir_100_anotasi.xlsx');current=source_sheet('dataset/uji_akhir_100_FINAL.xlsx');prior=pd.concat([pd.read_csv('dataset/'+n,keep_default_na=False) for n in ['pseudolabel_TERPILIH_threshold060.csv','pseudolabel_TERPILIH_060_CLEAN.csv','pseudolabel_kandidat_train_SETELAH_AUDIT_HOLDOUT.csv','PSEUDOLABEL_FINAL_SELECTED.csv']]);dev=pd.read_csv('dataset/development_human_clean_92.csv',keep_default_na=False);reference=pd.concat([hr,prior,current,old],ignore_index=True);ex=pd.concat([reference,draft,dev],ignore_index=True);usedvideos=set(reference.videoWebUrl)-{''};master=master[~master.comment_id.isin(ids(ex))&~master.text.map(norm).isin(texts(ex))&~master.hasil_hs.eq('HATE SPEECH')&~master.label_final.eq('HATE SPEECH')].copy();master=master[~master.text.map(norm).duplicated()];rows=sorted(master.to_dict('records'),key=lambda r:(r.get('videoWebUrl','') in usedvideos,hashlib.sha256(('42'+r['comment_id']).encode()).hexdigest()));rg=[grams(t) for t in reference.text];idx=collections.defaultdict(set)
 for i,g in enumerate(rg):
  for t in g:idx[t].add(i)
 accepted=[]
 for r in rows:
  g=grams(r['text']);cs=collections.Counter(i for t in g for i in idx.get(t,()));near=any(c/(len(g)+len(rg[i])-c)>=.80 for i,c in cs.items())
  if not near:
   for a in accepted:
    q=grams(a['text']);den=len(g|q)
    if den and len(g&q)/den>=.80:near=True;break
  if not near:accepted.append(r)
  if len(accepted)>=300:break
 
 if (OUT/'FINAL_TEST_ADDITIONAL_BLIND.xlsx').exists():
  expected=pd.read_excel(OUT/'FINAL_TEST_ADDITIONAL_BLIND.xlsx',keep_default_na=False);assert [r['comment_id'] for r in accepted]==list(expected.comment_id)
 return pd.DataFrame(accepted)


def prepare_independent_blind():
 rows=reproduce_independent_sampling().to_dict('records');path=OUT/'FINAL_TEST_ADDITIONAL_BLIND.xlsx'
 if path.exists():
  prior=pd.read_excel(path,keep_default_na=False)
  if prior.label_final_manusia.astype(str).str.strip().ne('').any() or prior.catatan_anotator.astype(str).str.strip().ne('').any():raise RuntimeError('Manual annotation present; refusing to overwrite blind workbook')
 blind=pd.DataFrame([{'test_id':f'TST{i:03d}','comment_id':r['comment_id'],'text':r['text'],'videoWebUrl':r.get('videoWebUrl',''),'label_final_manusia':'','catatan_anotator':''} for i,r in enumerate(rows,1)])
 blind.to_excel(path,index=False,sheet_name='BLIND');pd.DataFrame([dict(r,test_id=f'TST{i:03d}',sampling='seed42_unseen_video_priority_then_hash_near_screen') for i,r in enumerate(rows,1)]).to_csv(OUT/'FINAL_TEST_ADDITIONAL_KEY.csv',index=False,encoding='utf-8-sig');return blind
