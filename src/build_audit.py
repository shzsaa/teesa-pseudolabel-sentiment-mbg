if __name__ == '__main__':
 raise SystemExit('Historical stage driver retained for provenance. Use TA_Teesa_REVISION_ANALYSIS.ipynb for active reproduction.')
import csv,json,pathlib,re,zipfile,xml.etree.ElementTree as E,hashlib,collections,random,itertools,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
O=pathlib.Path('revision_v2_local');D=json.loads((O/'source_tables.json').read_text(encoding='utf-8'));sys.stdout.reconfigure(encoding='utf-8')
def get(n,s=None):
 ss=D['dataset/'+n];return [dict(r) for r in (ss[s] if s else next(iter(ss.values()))) if r.get('comment_id','').strip()]
def norm(t):return re.sub(r'[^\w\s]','',re.sub(r'\s+',' ',str(t).lower().strip()))
def label(x):
 x=str(x).strip().upper();return {'E':'EXCLUDE'}.get(x,x)
def ids(rs):return {r['comment_id'].strip() for r in rs if r.get('comment_id')}
def texts(rs):return {norm(r.get('text','')) for r in rs if norm(r.get('text',''))}
def count(rs,k):return dict(collections.Counter(r.get(k,'') for r in rs))
def save(n,rs,cols=None):
 cols=cols or list(dict.fromkeys(k for r in rs for k in r)) or ['status']
 with (O/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rs)
def md(n,t):(O/n).write_text(t,encoding='utf-8')
def xl(name,sheets):
 ns='http://schemas.openxmlformats.org/spreadsheetml/2006/main';rel='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
 def col(n):
  s=''
  while n:n,k=divmod(n-1,26);s=chr(65+k)+s
  return s
 with zipfile.ZipFile(O/name,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="'+rel+'/officeDocument" Target="xl/workbook.xml"/></Relationships>')
  wb=E.Element('workbook',xmlns=ns);sh=E.SubElement(wb,'sheets');rels=E.Element('Relationships',xmlns='http://schemas.openxmlformats.org/package/2006/relationships');ct=E.Element('Types',xmlns='http://schemas.openxmlformats.org/package/2006/content-types')
  E.SubElement(ct,'Default',Extension='rels',ContentType='application/vnd.openxmlformats-package.relationships+xml');E.SubElement(ct,'Default',Extension='xml',ContentType='application/xml');E.SubElement(ct,'Override',PartName='/xl/workbook.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml')
  for j,(sn,rows) in enumerate(sheets.items(),1):
   rows=list(rows);cols=list(dict.fromkeys(k for r in rows for k in r)) or ['status'];sheet=E.Element('worksheet',xmlns=ns);views=E.SubElement(sheet,'sheetViews');view=E.SubElement(views,'sheetView',workbookViewId='0');E.SubElement(view,'pane',ySplit='1',topLeftCell='A2',activePane='bottomLeft',state='frozen');sd=E.SubElement(sheet,'sheetData')
   for i,r in enumerate([dict(zip(cols,cols))]+rows,1):
    rr=E.SubElement(sd,'row',r=str(i))
    for k,c in enumerate(cols,1):
     v=r.get(c,'');v=json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else str(v if v is not None else '');v=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f]','',v)[:32767];cc=E.SubElement(rr,'c',r=f'{col(k)}{i}',t='inlineStr');E.SubElement(E.SubElement(cc,'is'),'t').text=v
   E.SubElement(sheet,'autoFilter',ref=f'A1:{col(len(cols))}{len(rows)+1}');z.writestr(f'xl/worksheets/sheet{j}.xml',E.tostring(sheet,encoding='utf-8',xml_declaration=True));E.SubElement(sh,'sheet',name=sn[:31],sheetId=str(j),attrib={'{'+rel+'}id':f'rId{j}'});E.SubElement(rels,'Relationship',Id=f'rId{j}',Type=rel+'/worksheet',Target=f'worksheets/sheet{j}.xml');E.SubElement(ct,'Override',PartName=f'/xl/worksheets/sheet{j}.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
  z.writestr('xl/workbook.xml',E.tostring(wb));z.writestr('xl/_rels/workbook.xml.rels',E.tostring(rels));z.writestr('[Content_Types].xml',E.tostring(ct))
master=get('dataset_mbg_master_setelah_hs.csv');M={r['comment_id']:r for r in master};current=get('uji_akhir_100_FINAL.xlsx');old=get('uji_akhir_100_LOCKED.xlsx');locked=get('FINAL_TEST_LOCKED_IDS.csv');ftids=ids(current)|ids(old)|ids(locked);fttexts=texts(current)|texts(old)
hs=[r for r in master if label(r.get('hasil_hs'))=='HATE SPEECH' or label(r.get('label_final'))=='HATE SPEECH'];hsids=ids(hs)
pilot=get('pilot_anotasi_200_final.xlsx','xl/worksheets/sheet1.xml');b1=get('batch_assisted_01_200.xlsx');b2=get('batch2_anotasi_terverifikasi.csv');a16=get('audit_16_komentar.xlsx');a100=get('audit_pseudolabel_100_BLIND.xlsx');target=get('targeted_annotation_150_BLIND.xlsx');am={r['comment_id']:r for r in a16};hr=[]
for source,rs,key in [('pilot_final',pilot,'label_final'),('batch1_audited',b1,'label_final_manusia'),('batch2_verified',b2,'label_final_manusia'),('audit100',a100,'label_final_manusia'),('targeted150',target,'label_final_manusia')]:
 for r in rs:
  y=label(r.get(key,''));original=y
  if source=='batch1_audited' and r['comment_id'] in am:y=label(am[r['comment_id']]['label_setelah_audit'])
  if y in ['POSITIF','NEGATIF','EXCLUDE']:hr.append({**r,'human_label':y,'original_label':original,'source':source,'text_norm':norm(r['text']),'eligibility':'EXCLUDE' if y=='EXCLUDE' else 'VALID'})
conflicts=[];ig=collections.defaultdict(list)
for r in hr:ig[r['comment_id']].append(r)
human=[]
for cid,rs in ig.items():
 if len({r['human_label'] for r in rs})>1:conflicts.extend({**r,'reason':'human_ID_disagreement'} for r in rs)
 else:human.append(rs[0])
trainbase=[r for r in human if r['comment_id'] not in ftids|hsids and r['text_norm'] not in fttexts]
def dedup(rs,key):
 groups=collections.defaultdict(list)
 for r in rs:groups[r['text_norm']].append(r)
 clean=[];removed=[]
 for t,rr in groups.items():
  if not t or len({r[key] for r in rr})>1:removed.extend({**r,'reason':key+'_text_conflict'} for r in rr)
  else:clean.append(rr[0]);removed.extend({**r,'reason':'duplicate_text_same_label'} for r in rr[1:])
 return clean,removed
elig,er=dedup(trainbase,'eligibility');pol,pr=dedup([r for r in trainbase if r['human_label']!='EXCLUDE'],'human_label');badelig={r['text_norm'] for r in er if r['reason']=='eligibility_text_conflict'};pq=[r for r in pol if r['text_norm'] in badelig];pol=[r for r in pol if r['text_norm'] not in badelig]
draft=[]
for p,ss in D.items():
 if '/batch_anotasi/' in p:
  for rs in ss.values():
   for r in rs:
    if any(label(r.get(k,'')) in ['POSITIF','NEGATIF','EXCLUDE'] for k in ['label_anotator_1','label_anotator_2']):draft.append({**r,'source_path':p,'status':'DRAFT_NOT_FINAL'})
blockedids=ids(hr)|ids(draft);blockedtexts=texts(hr)|texts(draft);steps=[];removed=[];pool=list(master)
def subtract(reason,pred):
 global pool
 before=len(pool);rej=[r for r in pool if pred(r)];pool=[r for r in pool if not pred(r)];steps.append({'stage':reason,'before':before,'removed':len(rej),'remaining':len(pool)});removed.extend({**r,'removal_reason':reason} for r in rej)
humanids=ids(hr);humantexts=texts(hr);draftids=ids(draft);drafttexts=texts(draft)
subtract('human_final_ID',lambda r:r['comment_id'] in humanids);subtract('human_final_normalized_text',lambda r:norm(r['text']) in humantexts);subtract('draft_ID_quarantine',lambda r:r['comment_id'] in draftids);subtract('draft_text_quarantine',lambda r:norm(r['text']) in drafttexts);subtract('old_or_current_test_ID',lambda r:r['comment_id'] in ftids);subtract('old_or_current_test_text',lambda r:norm(r['text']) in fttexts);subtract('confirmed_HS',lambda r:r['comment_id'] in hsids)
seen=set();dupids=set()
for r in pool:
 t=norm(r['text'])
 if not t or t in seen:dupids.add(r['comment_id'])
 else:seen.add(t)
subtract('internal_exact_normalized_duplicates',lambda r:r['comment_id'] in dupids)
save('pseudolabel_pool_clean.csv',pool);xl('pseudolabel_pool_reconciliation.xlsx',{'stages':steps,'removed_records':removed})
oldpseudo=get('PSEUDOLABEL_FINAL_SELECTED.csv');poolids=ids(pool);pseudo=[];changes=[]
for r in oldpseudo:
 reason=''
 if r['comment_id'] in blockedids:reason='human_or_draft_ID'
 elif norm(r['text']) in blockedtexts:reason='human_or_draft_normalized_text'
 elif r['comment_id'] not in poolids:reason='not_in_canonical_clean_pool'
 elif r.get('pred_LR')!=r.get('pred_SGD'):reason='model_disagreement'
 elif float(r.get('confidence_min',0))<.60:reason='confidence_below_060'
 elif float(r.get('prob_EXCLUDE',1))>=.40:reason='historical_eligibility_rejection'
 if reason:changes.append({**r,'change':'REMOVED','reason':reason})
 else:pseudo.append({**r,'provenance_status':'LEGACY_PREDICTIONS_RECONCILED_NOT_REFIT'})
save('PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv',pseudo);save('pseudolabel_changes.csv',changes)
rng=random.Random(42);audit=[]
for y,n in [('NEGATIF',100),('POSITIF',50)]:
 group=sorted([r for r in pseudo if r['pseudo_label']==y],key=lambda r:r['comment_id']);audit+=rng.sample(group,min(n,len(group)))
rng.shuffle(audit)
def blind(rs,prefix,idname):return [{idname:f'{prefix}{i:03d}','comment_id':r['comment_id'],'text':r['text'],'videoWebUrl':M.get(r['comment_id'],r).get('videoWebUrl',''),'label_final_manusia':'','catatan_anotator':''} for i,r in enumerate(rs,1)]
abr=blind(audit,'AUD','audit_id');xl('AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx',{'BLIND':abr});save('AUDIT_PSEUDOLABEL_FINAL_150_KEY.csv',[{'audit_id':a['audit_id'],**r} for a,r in zip(abr,audit)])
prior_names=['pseudolabel_TERPILIH_threshold060.csv','pseudolabel_TERPILIH_060_CLEAN.csv','pseudolabel_kandidat_train_SETELAH_AUDIT_HOLDOUT.csv','PSEUDOLABEL_FINAL_SELECTED.csv'];prior=[r for n in prior_names for r in get(n)];priorids=ids(prior);priortexts=texts(prior);dev=get('development_human_clean_92.csv');usedids=blockedids|ftids|priorids|ids(dev)|ids(audit);usedtexts=blockedtexts|fttexts|priortexts|texts(dev)|texts(audit)
indbase=[r for r in master if r['comment_id'] not in usedids|hsids and norm(r['text']) not in usedtexts];seen=set();indbase=[r for r in indbase if not(norm(r['text']) in seen or seen.add(norm(r['text'])))];usedvideos={r.get('videoWebUrl','') for r in hr+prior+current if r.get('videoWebUrl')};indbase=sorted(indbase,key=lambda r:(r.get('videoWebUrl','') in usedvideos,hashlib.sha256(('42'+r['comment_id']).encode()).hexdigest()))
def grams(t):
 t=norm(t);return {t[i:i+3] for i in range(max(1,len(t)-2))}
def sim(a,b):return len(a&b)/len(a|b) if a|b else 1.
reference=[r for r in hr+prior+current+old if r.get('text')];rg=[grams(r['text']) for r in reference];ri=collections.defaultdict(set)
for i,g in enumerate(rg):
 for t in g:ri[t].add(i)
ind=[];ind_rejected=[]
for r in indbase:
 g=grams(r['text']);cs=collections.Counter(i for t in g for i in ri.get(t,()));maxsim=0
 for i,c in cs.items():
  score=c/(len(g)+len(rg[i])-c);maxsim=max(maxsim,score)
  if score>=.80:break
 near=maxsim>=.80 or any(sim(g,grams(a['text']))>=.80 for a in ind)
 if near:ind_rejected.append({**r,'reason':'trigram_Jaccard_ge_080','max_reference_similarity':maxsim})
 else:ind.append(r)
 if len(ind)>=300:break
ibr=blind(ind,'TST','test_id');xl('FINAL_TEST_ADDITIONAL_BLIND.xlsx',{'BLIND':ibr});save('FINAL_TEST_ADDITIONAL_KEY.csv',[{'test_id':a['test_id'],**r,'sampling':'seed42_unseen_video_priority_then_hash_near_screen','previously_used_video':r.get('videoWebUrl','') in usedvideos} for a,r in zip(ibr,ind)])
xl('independent_test_provenance.xlsx',{'eligible_before_near_screen':indbase,'near_rejections':ind_rejected,'prior_pseudo_sources':[{'source':n,'rows':len(get(n))} for n in prior_names]});save('pseudolabel_pool_after_test_reservation.csv',[r for r in pool if r['comment_id'] not in ids(ind) and norm(r['text']) not in texts(ind)])
canonical_names={'dataset_mbg_master_setelah_hs.csv','pilot_anotasi_200_final.xlsx','batch_assisted_01_200.xlsx','batch2_anotasi_terverifikasi.csv','audit_16_komentar.xlsx','audit_pseudolabel_100_BLIND.xlsx','targeted_annotation_150_BLIND.xlsx','uji_akhir_100_FINAL.xlsx','hasil_adjudikasi_hate_speech.xlsx','3__pilot_anotasi_200_anotator2.xlsx'}
inv=[]
for base in ['dataset','GOOGLE COLAB','PAPER']:
 for p in pathlib.Path(base).rglob('*'):
  if not p.is_file():continue
  rel=p.as_posix();ss=D.get(rel,{});rr=[r for rs in ss.values() for r in rs];columns=list(dict.fromkeys(k for r in rr for k in r));labs={k:count([r for r in rr if r.get(k,'')],k) for k in columns if any(t in k.lower() for t in ['label','eligibility','keputusan_final_hs'])};status='CANONICAL' if p.name in canonical_names or p.suffix=='.ipynb' else 'HISTORICAL'
  if 'batch_anotasi/' in rel or 'label_saran' in p.name or 'positif_negatif_4515' in p.name:status='NEEDS_REVIEW'
  if 'KUNCI' in p.name or 'arsip' in p.name:status='ARCHIVE'
  role='historical derived artifact'
  if p.name in canonical_names:role='evidence source; see canonical registry'
  if p.suffix=='.pdf':role='primary revision requirements; 21 pages extracted';status='CANONICAL'
  if p.suffix=='.docx':role='original paper; historical manuscript'
  inv.append({'file_name':p.name,'relative_path':rel,'file_type':p.suffix,'total_rows':len(rr) if ss else '','columns':columns,'unique_comment_id':len(ids(rr)) if ss else '','detected_labels':labs,'inferred_role':role,'status':status,'notes':{'worksheets':{k:len(v) for k,v in ss.items()},'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'row_count_rule':'nonempty rows after detected header, all sheets; IDs dedup across sheets'}})
xl('file_inventory.xlsx',{'inventory':inv});save('source_sha256.csv',[{'relative_path':r['relative_path'],'sha256':r['notes']['sha256']} for r in inv])
save('canonical_human_records.csv',hr);save('canonical_human.csv',human);save('canonical_eligibility.csv',elig);save('canonical_polarity_training.csv',pol);save('draft_records_NOT_FINAL.csv',draft)
registry=[]
for role,source,rs,status,why in [
 ('master','dataset/dataset_mbg_master_setelah_hs.csv',master,'CANONICAL','4706 unique IDs, agree with screened source; pilot-only label_final incomplete'),
 ('human annotation','revision_v2_local/canonical_human.csv',human,'CANONICAL','full pilot200 + audited batch1 + verified batch2 + audit100 + targeted150'),
 ('eligibility','revision_v2_local/canonical_eligibility.csv',elig,'CANONICAL','human only; normalized text dedup; disagreements quarantined; test excluded'),
 ('polarity training','revision_v2_local/canonical_polarity_training.csv',pol,'CANONICAL','binary human only; ID and eligibility/polarity conflicts excluded'),
 ('final pseudo','revision_v2_local/PSEUDOLABEL_FINAL_SELECTED_CLEAN.csv',pseudo,'NEEDS_REVIEW','legacy predictions reconciled, not refit; human overrides machine'),
 ('final test','dataset/uji_akhir_100_FINAL.xlsx',current,'CANONICAL','100 complete human labels; historical predictions match 62 polarities; unchanged'),
 ('annotation audit','dataset/audit_16_komentar.xlsx; dataset/audit_pseudolabel_100_BLIND.xlsx',a16+a100,'CANONICAL','audit16 overrides earlier batch1, not independent human disagreement'),
 ('helper development','human-only 5-fold OOF; no independent fixed dev file',pol,'NEEDS_REVIEW','development92 overlaps training and is HISTORICAL ONLY; sklearn execution blocked'),
 ('final notebook source','GOOGLE COLAB/TA_Teesa_FINAL_Semilabel_NB_SVM_RF_DENGAN_GAMBAR.ipynb',[],'CANONICAL','single notebook; configurations and saved outputs inspected, original immutable'),
 ('draft','revision_v2_local/draft_records_NOT_FINAL.csv',draft,'NEEDS_REVIEW','single annotator draft, not final')]:registry.append({'role':role,'source':source,'rows':len(rs),'status':status,'rationale':why})
xl('canonical_registry.xlsx',{'registry':registry,'human_ID_conflicts':conflicts,'eligibility_removed':er,'polarity_removed':pr,'polarity_quarantine':pq,'draft':draft,'pseudo_conflicts':changes})
# Replay old notebook exactly, omitting pilot EXCLUDE as original code did.
historical=[r for r in hr if not(r['source']=='pilot_final' and r['human_label']=='EXCLUDE')];he,her=dedup(historical,'eligibility');hp,hpr=dedup([r for r in historical if r['human_label']!='EXCLUDE'],'human_label');hids=ids(historical);ht=texts(historical);cp=ids(current);ct=texts(current);p=list(master);oldstages=[];oldrem=[]
for reason,pred in [('human_or_current_test_or_HS_ID',lambda r:r['comment_id'] in hids|cp|hsids),('human_or_current_test_text',lambda r:norm(r['text']) in ht|ct)]:
 before=len(p);rej=[r for r in p if pred(r)];p=[r for r in p if not pred(r)];oldstages.append({'stage':reason,'before':before,'removed':len(rej),'remaining':len(p)});oldrem.extend({**r,'reason':reason} for r in rej)
before=len(p);seen=set();pp=[];dd=[]
for r in p:
 if norm(r['text']) in seen:dd.append({**r,'reason':'internal_duplicate'})
 else:seen.add(norm(r['text']));pp.append(r)
oldstages.append({'stage':'internal_duplicates','before':before,'removed':len(dd),'remaining':len(pp)});oldrem+=dd
raw=next(iter(D['dataset/1. dataset_mbg_raw_combined_5199.csv'].values()));cleaned=get('dataset_mbg_cleaned_master.csv');ck=collections.Counter((r.get('cid',''),r.get('text','')) for r in cleaned);raw_removed=[]
for r in raw:
 k=(r.get('cid',''),r.get('text',''))
 if ck[k]:ck[k]-=1
 else:raw_removed.append(r)
flow_excluded=[r for r in cleaned if r['comment_id'] not in M]
testhist=[{'comment_id':cid,'old_locked':cid in ids(old),'current_final':cid in ids(current),'note':'ID replacement history; current unchanged'} for cid in sorted(ids(old)^ids(current))]
counts=[]
for stage,rs,key in [('raw',raw,None),('cleaned',cleaned,None),('relevant master',master,None),('historical human',historical,'human_label'),('historical eligibility',he,'eligibility'),('historical polarity',hp,'human_label'),('canonical human records',hr,'human_label'),('canonical unique human',human,'human_label'),('canonical eligibility',elig,'eligibility'),('canonical polarity',pol,'human_label'),('draft NOT FINAL',draft,None),('old test',old,None),('current test',current,'label_final_manusia'),('historical pool reconstructed',pp,None),('canonical pool',pool,None),('historical eligibility-passed',get('POOL_SETELAH_ELIGIBILITY.csv'),None),('historical pseudo final',oldpseudo,'pseudo_label'),('reconciled clean legacy pseudo',pseudo,'pseudo_label'),('blind audit',audit,'pseudo_label'),('additional test candidates',ind,None)]:counts.append({'stage':stage,'count':len(rs),'labels':count(rs,key) if key else ''})
xl('data_reconciliation.xlsx',{'counts':counts,'legacy_pool_stages':oldstages,'legacy_pool_removed':oldrem,'canonical_pool_stages':steps,'canonical_pool_removed':removed,'raw_unmatched_to_cleaned':raw_removed,'cleaned_not_relevant':flow_excluded,'old_current_test_history':testhist,'historical_elig_removed':her,'historical_polarity_removed':hpr})
subsets={'human_train':pol,'pseudo_clean':pseudo,'pseudo_old':oldpseudo,'current_test':current,'old_test':old,'audit100':a100,'historical_development92':dev,'additional_test':ind,'blind_pseudo_audit':audit};comparisons=[('human_train','current_test'),('pseudo_old','current_test'),('pseudo_clean','current_test'),('audit100','current_test'),('historical_development92','human_train'),('additional_test','human_train'),('additional_test','pseudo_old'),('additional_test','blind_pseudo_audit')];exact=[];overlaps=[];internals=[];vidrows=[]
for name,rs in subsets.items():
 for kind,func in [('ID',lambda r:r['comment_id']),('normalized_text',lambda r:norm(r.get('text','')))]:
  gg=collections.defaultdict(list)
  for r in rs:gg[func(r)].append(r)
  for value,rr in gg.items():
   if value and len(rr)>1:internals.append({'subset':name,'type':kind,'value':value,'count':len(rr),'IDs':sorted(ids(rr))})
for an,bn in comparisons:
 aa=subsets[an];bb=subsets[bn];va={M.get(r['comment_id'],r).get('videoWebUrl','') for r in aa}-{''};vb={M.get(r['comment_id'],r).get('videoWebUrl','') for r in bb}-{''};overlaps.append({'subset_A':an,'subset_B':bn,'ID_overlap':len(ids(aa)&ids(bb)),'normalized_text_overlap':len(texts(aa)&texts(bb)),'video_overlap':len(va&vb),'videos_A':len(va),'videos_B':len(vb)})
 for a in aa:
  for b in bb:
   if a['comment_id']==b['comment_id'] or norm(a.get('text',''))==norm(b.get('text','')):exact.append({'subset_A':an,'subset_B':bn,'ID_A':a['comment_id'],'ID_B':b['comment_id'],'same_ID':a['comment_id']==b['comment_id'],'text_A':a.get('text',''),'text_B':b.get('text','')})
 for v in sorted(va&vb):vidrows.append({'subset_A':an,'subset_B':bn,'videoWebUrl':v,'count_A':sum(M.get(r['comment_id'],r).get('videoWebUrl','')==v for r in aa),'count_B':sum(M.get(r['comment_id'],r).get('videoWebUrl','')==v for r in bb)})
near=[]
for an,bn in [('human_train','current_test'),('pseudo_old','current_test'),('audit100','current_test'),('human_train','pseudo_clean'),('additional_test','human_train'),('additional_test','pseudo_old')]:
 aa=subsets[an];bb=subsets[bn];ag=[grams(a.get('text','')) for a in aa];idx=collections.defaultdict(set)
 for i,g in enumerate(ag):
  for t in g:idx[t].add(i)
 for b in bb:
  g=grams(b.get('text',''));cs=collections.Counter(i for t in g for i in idx.get(t,()))
  for i,c in cs.items():
   a=aa[i];score=c/(len(g)+len(ag[i])-c)
   if score>=.65 and norm(a.get('text',''))!=norm(b.get('text','')):near.append({'ID_A':a['comment_id'],'ID_B':b['comment_id'],'subset_A':an,'subset_B':bn,'text_A':a.get('text',''),'text_B':b.get('text',''),'normalized_text_A':norm(a.get('text','')),'normalized_text_B':norm(b.get('text','')),'similarity_score':score,'metric':'character_trigram_Jaccard','source_video_A':M.get(a['comment_id'],a).get('videoWebUrl',''),'source_video_B':M.get(b['comment_id'],b).get('videoWebUrl',''),'human_review_decision':''})
xl('near_duplicate_review.xlsx',{'review_pairs':near,'method':[{'metric':'Jaccard of notebook-normalized character trigram sets','review_threshold':.65,'additional_test_reject_threshold':.80,'note':'lexical heuristic; not semantic equivalence'}]})
textconf=[]
for t,rr in itertools.groupby(sorted(hr,key=lambda r:r['text_norm']),key=lambda r:r['text_norm']):
 rr=list(rr)
 if len({r['human_label'] for r in rr})>1:textconf.extend({**r,'reason':'different_human_labels_same_normalized_text'} for r in rr)
xl('leakage_audit.xlsx',{'pair_summary':overlaps,'exact_pairs':exact,'internal_duplicates':internals,'human_text_conflicts':textconf,'human_ID_conflicts':conflicts,'human_pseudo_removed':changes,'source_video_overlap':vidrows,'test_history':testhist})
print('Core audit done',len(master),len(human),len(elig),len(pol),len(pseudo),len(audit),len(ind),flush=True)

import pickle
with (O/"audit_state.pkl").open("wb") as f:pickle.dump({k:v for k,v in globals().copy().items() if k in ["master","human","hr","elig","pol","he","hp","her","hpr","historical","oldstages","oldrem","pool","pseudo","oldpseudo","changes","draft","hs","counts","overlaps","near","testhist","conflicts","textconf","ind","indbase","audit","raw_removed","flow_excluded","pilot","usedvideos","priorids","steps","inv","er","pr","pq"]},f)
