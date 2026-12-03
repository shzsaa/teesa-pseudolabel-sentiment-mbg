if __name__ == '__main__':
 raise SystemExit('Historical stage driver retained for provenance. Use TA_Teesa_REVISION_ANALYSIS.ipynb for active reproduction.')
import pickle,pathlib,json,csv,collections,zipfile,xml.etree.ElementTree as E,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
O=pathlib.Path('revision_v2_local');globals().update(pickle.load((O/'audit_state.pkl').open('rb')))
def count(rs,k):return dict(collections.Counter(r.get(k,'') for r in rs))
def ids(rs):return {r['comment_id'] for r in rs}
def md(n,t):(O/n).write_text(t,encoding='utf-8')
def save(n,rs):
 keys=list(dict.fromkeys(k for r in rs for k in r))
 with (O/n).open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rs)
md('CANONICAL_REGISTRY_REPORT.md',f'''# Canonical registry

Primary requirements: all 21 pages of the supervisor review in PAPER, extracted into REVIEW_FULL_TEXT.txt. Original files remain immutable; SHA256 manifest provided.

Master {len(master)} IDs agrees with relevant screened source IDs/text; master label_final is incomplete pilot-era annotation, not a complete human ground truth. Full Pilot Final contains 200 decisions (135 NEGATIF,55 POSITIF,10 EXCLUDE); the original notebook loaded only Dataset Siap Model (190 polarities). Corrected human registry has {len(hr)} records / {len(human)} unique IDs, labels {count(human,'human_label')}. Final test is separately protected.

Priority: adjudicated human audit overrides its earlier batch1 annotation; independent human conflicts are quarantined, never relabeled automatically. Human always overrides machine. MBG0882 confirmed human evidence: {[(r['source'],r['human_label']) for r in human if r['comment_id']=='MBG0882']}. It is removed from pseudo and retained as EXCLUDE.

Drafts: {len(draft)} filled records from batch_anotasi sheets, not final. Their IDs/text are quarantined from sampling. Eligibility {len(elig)}; binary polarity training {len(pol)}; text disagreement details in canonical registry and leakage workbooks. Human decisions remain preserved even when not fitted. Annotation authorship and independence of assisted batches cannot be established from filenames.

Clean pseudo is a reconciliation of legacy predictions, not a newly refitted model output. Status NEEDS_REVIEW: sklearn missing; network pip blocked with WinError10013. Exact notebook helper configurations are provided for execution in analysis_runtime.py and revision notebook. development_human_clean_92.csv is HISTORICAL ONLY.
''')
identity=[len(historical)-len(he),len(ids(hs)-ids(historical)-ids([r for r in master if r['comment_id'] in ids(__import__('json').loads((O/'source_tables.json').read_text(encoding='utf-8'))['dataset/uji_akhir_100_FINAL.xlsx']['xl/worksheets/sheet1.xml'])])),oldstages[1]['removed'],oldstages[2]['removed']]
md('DATA_RECONCILIATION_REPORT.md',f'''# Data reconciliation

{json.dumps(counts,ensure_ascii=False,indent=2)}

Historical replay: {len(historical)} human decisions -> {len(he)} eligibility and {len(hp)} polarity. Historical pool replay stages: {json.dumps(oldstages)}.

Proposed 136 decomposition is checked from actual exclusions: {identity} sum={sum(identity)}. Direct arithmetic: 4706 - {len(he)} - 100 - {oldstages[-1]['remaining']} = {4706-len(he)-100-oldstages[-1]['remaining']}. The 7 data are historical eligibility duplicate/conflict exclusions; workbook contains IDs and reasons. This is a historical accounting identity, not a revised partition. Revised flow includes pilot EXCLUDE and draft quarantine, so old counts cannot be copied into revised methods.

Raw 5199 -> cleaned4987 difference212; exact (cid,text) multiset has {len(raw_removed)} unmatched raw rows. Raw lacks MBG IDs; source files do not establish individual cleaning reasons, which are not invented. Cleaned->relevant excludes {len(flow_excluded)} IDs (281 expected). Relevant MBG does not imply binary eligibility.

Test history: {json.dumps(testhist)}. MBG2356/MBG1810 replacement is documented, both old/current sets protected, current test unchanged. Current labels53 NEGATIF/9 POSITIF/38 EXCLUDE are inventory only; never used for tuning.

Revised stages and every excluded ID are in pseudolabel_pool_reconciliation.xlsx. Legacy vs revised quantities are separate throughout.
''')
md('PSEUDOLABEL_CHANGELOG.md',f'''# Pseudo-label changelog

Old final {len(oldpseudo)} -> clean reconciled legacy {len(pseudo)}; removed {len(changes)}, added0, changed labels0. Reasons {count(changes,'reason')}. Every removed ID is in pseudolabel_changes.csv. MBG0882 human EXCLUDE overrides pseudo NEGATIF.

This is not helper refit reproduction. Historical eligibility0.40 and minimum confidence0.60 define the legacy artifact; no new threshold was selected. Fresh helper analysis is blocked by missing sklearn. Confidence is not ground truth or evidence of correct annotation.

Blind audit: seed42, stratified random.sample, target100 NEGATIF/50 POSITIF, shuffled before export. Achieved {count(audit,'pseudo_label')}. Separate KEY never populates human columns. The current blind sample audits reconciled legacy final. If a newly refitted final is adopted, a fresh versioned audit is required; do not silently reuse this sample as evidence for a different pseudo dataset.
''')
md('LEAKAGE_REPORT.md',f'''# Leakage audit

Notebook normalization: lowercase/strip, collapse whitespace, remove non-word/non-space. Exact ID/text checked; near duplicates use character-trigram Jaccard >=0.65: {len(near)} review pairs. Lexical similarity is not proof of semantic equivalence. Additional candidate rejection >=0.80. Current test is never deleted/replaced/relabeled.

{json.dumps(overlaps,ensure_ascii=False,indent=2)}

Source video overlap counts and repeated normalized text appear in leakage_audit.xlsx. No disjoint-video independence claim if source overlap remains. Master omits reply-chain fields; raw cid/source metadata exists, but a complete thread dependency cannot be reconstructed reliably from available master columns. Raw createTimeISO is comment creation time, not asserted scraping time; source_raw_file names are preserved as acquisition provenance clues.

Historical development92 overlaps revised training {len(ids(dev)&ids(pol)) if 'dev' in globals() else next(r['ID_overlap'] for r in overlaps if r['subset_A']=='historical_development92')}/92 and is HISTORICAL ONLY. Pipelines fit TF-IDF within CV in provided execution code. No downstream final models refitted.

Additional independent test candidates: {len(ind)} selected from {len(indbase)} eligible before near screening. Exclusions union every historically accepted pseudo stage ({len(priorids)} unique IDs), confirmed human, drafts, historical development, all old/current final test, pseudo audit. Reservation is made before any new fitting; future helper code uses pseudolabel_pool_after_test_reservation.csv. Procedure fixed before prediction inspection: prioritize unseen source video, then SHA256(seed42+ID), reject near duplicates to protected subsets and earlier selected candidates. No model-assisted sampling used. Unseen-video selected {sum(r.get('videoWebUrl','') not in usedvideos for r in ind)}. This sample is not claimed to represent TikTok population sentiment. Historical eligibility can only be audited against supplied files and notebook; undocumented use still requires researcher confirmation. Human labels remain empty.
''')
# Historical OOF aggregate reconstruction, never present it as a new execution.
D=json.loads((O/'source_tables.json').read_text(encoding='utf-8'));legacy=D['dataset/threshold_eligibility_LR.csv']['csv'];ne=sum(r['eligibility']=='EXCLUDE' for r in he);nv=len(he)-ne;hist=[]
def div(a,b):return a/b if b else 0
for r in legacy:
 t=float(r['threshold_EXCLUDE'])
 if not any(abs(t-x)<1e-7 for x in [.30,.35,.40,.45,.50,.55,.60]):continue
 pe=int(r['pred_EXCLUDE']);poss=[tp for tp in range(ne+1) if abs(tp/ne-float(r['recall_EXCLUDE']))<=.000051 and abs(tp/pe-float(r['precision_EXCLUDE']))<=.000051]
 if len(poss)!=1:continue
 tp=poss[0];fp=pe-tp;fn=ne-tp;tn=nv-fp;pr=div(tp,pe);rc=tp/ne;pv=div(tn,tn+fn);rv=tn/nv;fe=div(2*pr*rc,pr+rc);fv=div(2*pv*rv,pv+rv)
 hist.append({'threshold':t,'Accuracy':(tp+tn)/len(he),'Balanced Accuracy':(rc+rv)/2,'Macro F1':(fe+fv)/2,'Precision EXCLUDE':pr,'Recall EXCLUDE':rc,'F1 EXCLUDE':fe,'Precision VALID':pv,'Recall VALID':rv,'F1 VALID':fv,'predicted EXCLUDE':pe,'predicted VALID':len(he)-pe,'VALID salah ditolak':fp,'EXCLUDE salah diterima':fn,'VALID coverage':(len(he)-pe)/len(he),'VALID retention':rv,'TN_VALID':tn,'FP_VALID_to_EXCLUDE':fp,'FN_EXCLUDE_to_VALID':fn,'TP_EXCLUDE':tp,'n':len(he),'status':'HISTORICAL_RECONSTRUCTED_NOT_REVISION_OOF'})
save('eligibility_threshold_results_HISTORICAL.csv',hist)
keys=['Accuracy','Balanced Accuracy','Macro F1','Precision EXCLUDE','Recall EXCLUDE','F1 EXCLUDE','Precision VALID','Recall VALID','F1 VALID','predicted EXCLUDE','predicted VALID','VALID salah ditolak','EXCLUDE salah diterima','VALID coverage']
save('eligibility_threshold_results.csv',[{'threshold':t,**{k:'' for k in keys},'status':'BLOCKED_SKLEARN_MISSING_NOT_EXECUTED'} for t in [.30,.35,.40,.45,.50,.55,.60]])
for t in [.4,.5]:
 r=next((r for r in hist if abs(r['threshold']-t)<1e-7),None);fig,ax=plt.subplots(figsize=(7,6))
 if r:
  cm=np.array([[r['TN_VALID'],r['FP_VALID_to_EXCLUDE']],[r['FN_EXCLUDE_to_VALID'],r['TP_EXCLUDE']]]);ax.imshow(cm,cmap='Blues');ax.set_xticks([0,1],['VALID','EXCLUDE']);ax.set_yticks([0,1],['VALID','EXCLUDE']);ax.set_xlabel('Predicted');ax.set_ylabel('Human actual')
  for (i,j),v in np.ndenumerate(cm):ax.text(j,i,str(v),ha='center',va='center',fontsize=20)
 ax.set_title(f'HISTORICAL ONLY n={len(he)}; threshold {t:.2f}\nRevised OOF NOT EXECUTED');fig.tight_layout();fig.savefig(O/f'eligibility_cm_t{int(t*100):03d}.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(9,5))
for k in ['Precision EXCLUDE','Recall EXCLUDE','VALID retention','VALID coverage']:ax.plot([r['threshold'] for r in hist],[r[k] for r in hist],marker='o',label=k)
ax.set(xlabel='P(EXCLUDE) threshold',ylabel='Rate',ylim=(0,1),title='HISTORICAL ONLY: saved OOF aggregates\nRevised canonical OOF NOT EXECUTED');ax.legend();fig.tight_layout();fig.savefig(O/'eligibility_tradeoff.png',dpi=180);plt.close(fig)
md('ELIGIBILITY_ANALYSIS.md',f'''# Eligibility analysis

Revised OOF has NOT run. sklearn missing; pip network blocked. Requested eligibility_threshold_results.csv has blank metrics and explicit BLOCKED status, not invented results. Execution code uses human-only 5-fold StratifiedKFold(shuffle=True,random_state42), fold-local TF-IDF ngrams(1,2),min_df2, LR balanced,max_iter1000. Neither old nor current final test enters fitting or selection.

Historical reference: separate eligibility_threshold_results_HISTORICAL.csv reconstructs confusion counts uniquely consistent with saved rounded precision/recall, from replayed support {ne} EXCLUDE/{nv} VALID. PNGs are visibly HISTORICAL; they do not evaluate corrected canonical data. Raw OOF probabilities were not saved. VALID coverage = predicted VALID/all data; VALID retention = true VALID accepted/human VALID.

No revised threshold selected. The historical0.40 remains a documented old configuration. Run notebook stage5 once sklearn is available; select a validation criterion before any future final evaluation. Report both erroneous rejection of VALID and erroneous acceptance of EXCLUDE. No claim of calibrated confidence or verified pseudo quality until human audit.
''')
legacyvalid=[r for r in D['dataset/POOL_SETELAH_ELIGIBILITY.csv']['csv'] if r['comment_id'] in ids(pool)];hthr=[]
for t in [.6,.7,.8]:
 rr=[r for r in legacyvalid if r.get('pred_LR')==r.get('pred_SGD') and float(r.get('confidence_min',0))>=t];cs=[float(r['confidence_min']) for r in rr];hthr.append({'threshold':t,'accepted_count':len(rr),'NEGATIF':sum(r['pred_LR']=='NEGATIF' for r in rr),'POSITIF':sum(r['pred_LR']=='POSITIF' for r in rr),'acceptance_rate':len(rr)/len(legacyvalid),'mean_confidence':float(np.mean(cs)) if cs else '', 'median_confidence':float(np.median(cs)) if cs else '', 'denominator':len(legacyvalid),'status':'LEGACY_PREDICTIONS_RECONCILED_NOT_REFIT'})
save('pseudolabel_threshold_results_HISTORICAL.csv',hthr);save('pseudolabel_threshold_results.csv',[{'threshold':t,'accepted_count':'','NEGATIF':'','POSITIF':'','acceptance_rate':'','mean_confidence':'','median_confidence':'','status':'BLOCKED_SKLEARN_MISSING_NOT_EXECUTED'} for t in [.6,.7,.8]])
fig,ax=plt.subplots(figsize=(8,5));ax.bar([str(r['threshold']) for r in hthr],[r['accepted_count'] for r in hthr]);ax.set(xlabel='Minimum LR / SGD confidence',ylabel='Accepted count',title='HISTORICAL predictions reconciled only\nHelper refit NOT EXECUTED');fig.tight_layout();fig.savefig(O/'pseudolabel_threshold_coverage.png',dpi=180);plt.close(fig)
fig,ax=plt.subplots(figsize=(13,12));ax.axis('off');lines=['Raw:5199','Cleaned:4987 (-212)','Relevant master:4706 (-281)',f'Human decisions:{len(hr)} / unique:{len(human)} | current final test:100 separate',f'Eligibility:{len(elig)} | binary polarity training:{len(pol)}',f'Canonical unlabeled:{len(pool)} (human/draft/test/HS/duplicate exclusion)',f'Legacy final reconciled:{len(pseudo)} | new helper refit:BLOCKED',f'Blind pseudo audit:{len(audit)} | reserved additional test:{len(ind)}','WAITING FOR HUMAN ANNOTATION; no final downstream retraining']
for i,line in enumerate(lines):
 y=.96-i*.105;ax.text(.5,y,line,ha='center',va='center',fontsize=12,bbox=dict(boxstyle='round,pad=.6',facecolor='#e8f1fa',edgecolor='#375a7f'))
 if i<len(lines)-1:ax.annotate('',xy=(.5,y-.075),xytext=(.5,y-.035),arrowprops=dict(arrowstyle='->'))
fig.tight_layout();fig.savefig(O/'data_flowchart.png',dpi=180);plt.close(fig)
def lab(x):return str(x).strip().upper()
pairs=[(lab(r.get('Anotator 1','')),lab(r.get('Anotator 2',''))) for r in pilot];pairs=[p for p in pairs if all(p)];agreement=sum(a==b for a,b in pairs)/len(pairs);ca=collections.Counter(a for a,b in pairs);cb=collections.Counter(b for a,b in pairs);chance=sum(ca[k]*cb[k] for k in ca)/(len(pairs)**2);kappa=(agreement-chance)/(1-chance)
md('ANNOTATION_RELIABILITY.md',f'''# Annotation reliability

Pilot Final columns Anotator1/Anotator2: n={len(pairs)}, agreement={agreement:.6f}, Cohen kappa={kappa:.6f}. These are pre-adjudication column values, not human vs model agreement. Batch1 assisted source displays predictions; do not call it blind. Annotations provenance/independence should be confirmed by researcher.

Manual guideline: POSITIF = clear favorable MBG evaluation; NEGATIF = clear unfavorable MBG evaluation; EXCLUDE = unclear binary polarity, factual/ambiguous/context unavailable/off-topic. Relevance does not imply polarity. Inspect available video context, document mixed sentiment/sarcasm/emoji/negation cases, and adjudicate disagreement with recorded rationale. Human labels must not be inferred from model keys. Record annotator identity and adjudication dates separately.
''')
for p in pathlib.Path('PAPER').glob('*.docx'):
 z=zipfile.ZipFile(p);root=E.fromstring(z.read('word/document.xml'));md('ORIGINAL_PAPER_EXTRACTED.txt','\n'.join(''.join(n.itertext()) for n in root.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p')))
summary={'canonical_master_count':len(master),'canonical_human_count':len(human),'human_records':len(hr),'eligibility_count':len(elig),'polarity_training_count':len(pol),'cleaned_legacy_pseudo_count':len(pseudo),'audit_blind_count':len(audit),'independent_test_candidate_count':len(ind),'human_ID_conflict_records':len(conflicts),'human_text_conflict_records':len(textconf),'draft_requires_confirmation':len(draft),'new_OOF_and_helper_refit':'BLOCKED: sklearn missing','manual_files':['AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx','FINAL_TEST_ADDITIONAL_BLIND.xlsx']}
(O/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8');sys.stdout.reconfigure(encoding='utf-8');print(json.dumps(summary,ensure_ascii=False,indent=2))
