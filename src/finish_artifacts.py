if __name__ == '__main__':
 raise SystemExit('Historical stage driver retained for provenance. Use TA_Teesa_REVISION_ANALYSIS.ipynb for active reproduction.')
from pathlib import Path
import sys,json,hashlib,zipfile,xml.etree.ElementTree as E
O=Path('revision_v2_local');sys.path[:0]=[str(O/'_packages'),str(O)]
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
s=json.loads((O/'summary.json').read_text(encoding='utf-8'))
fig,ax=plt.subplots(figsize=(17,13));ax.set_xlim(0,17);ax.set_ylim(0,13);ax.axis('off')
def box(x,y,t,color='#e7f0fa',size=12):ax.text(x,y,t,ha='center',va='center',fontsize=size,bbox=dict(boxstyle='round,pad=.65',facecolor=color,edgecolor='#315879'))
def arrow(a,b):ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',color='#315879',lw=1.5))
box(8.5,12.4,'RAW 5,199');box(8.5,11.25,'CLEANED 4,987\n212 raw rows not retained');box(8.5,10.05,'RELEVANT MASTER 4,706\n281 cleaned IDs not retained');arrow((8.5,12.05),(8.5,11.7));arrow((8.5,10.8),(8.5,10.5))
box(3.4,8.5,'HUMAN ANNOTATION\n850 records / 849 unique IDs');box(13.2,8.5,'CURRENT FINAL TEST 100\n53 NEG / 9 POS / 38 EXCLUDE\nInventory + leakage audit only','#fff0d9',11);arrow((7.2,9.6),(3.4,9));arrow((9.8,9.6),(13.2,9))
box(3.4,6.85,'FIT DATA\nEligibility 840: 667 VALID / 173 EXCLUDE\nPolarity 667: 510 NEG / 157 POS',size=11);arrow((3.4,8.05),(3.4,7.35))
box(10.65,6.7,'CLEAN UNLABELED POOL 3,620\n849 human IDs + 76 human-text matches\n9 draft IDs + 100 test IDs + 9 test-text matches\n1 HS + 42 internal duplicates excluded',size=10);arrow((8.5,9.6),(10.65,7.55))
box(14.25,4.8,'RESERVED ADDITIONAL TEST 300\nBlank human labels\nAll 11 videos already seen elsewhere','#fff0d9',10);box(8.9,4.8,'HELPER INPUT 3,320\n300 candidates reserved before new model use',size=10);arrow((10.65,6),(14.25,5.35));arrow((10.65,6),(8.9,5.35))
box(3.4,4.8,'ELIGIBILITY OOF\n5 folds; fold-local TF-IDF\nThreshold grid 0.30-0.60',size=11);arrow((3.4,6.35),(3.4,5.35))
box(8.9,3.35,'ELIGIBILITY-PASSED 1,964\nFrozen threshold P(EXCLUDE) < 0.40');arrow((8.9,4.3),(8.9,3.8))
box(8.9,1.95,'PSEUDO FINAL 1,429\nLR = SGD; min confidence >= 0.60\n1,232 NEG / 197 POS',size=11);arrow((8.9,2.9),(8.9,2.4))
box(3.2,1.75,'BLIND PSEUDO AUDIT 150\n100 predicted NEG / 50 predicted POS\nSample OF pseudo final, not an extra partition','#e7f6ed',10);arrow((7.1,1.95),(5.1,1.95))
ax.text(8.5,.45,'STOP: WAITING FOR HUMAN ANNOTATION — no final downstream evaluation or paper revision',ha='center',fontsize=12,fontweight='bold');fig.tight_layout();fig.savefig(O/'data_flowchart.png',dpi=180);plt.close(fig)
# Clarify historical audit names preserved from the earlier completed evidence.
p=O/'leakage_audit.xlsx';sheets=pd.read_excel(p,sheet_name=None,keep_default_na=False)
for df in sheets.values():
 for col in ['subset_A','subset_B','subset']:
  if col in df:df[col]=df[col].replace({'blind_pseudo_audit':'historical_provisional_audit150'})
with pd.ExcelWriter(p,engine='openpyxl') as w:
 for name,df in sheets.items():df.to_excel(w,sheet_name=name,index=False);w.sheets[name].freeze_panes='A2'
# Enhance inventory roles using observed content relationships and source hashes.
p=O/'file_inventory.xlsx';inventory=pd.read_excel(p,keep_default_na=False)
rolemap={'1. dataset_mbg_raw_combined_5199.csv':('CANONICAL','raw source','5199 rows; native TikTok cid; master IDs assigned after cleaning'),'dataset_mbg_cleaned_master.csv':('CANONICAL','cleaned source','4987 unique MBG IDs; master is a 4706-ID subset'),'dataset_mbg_untuk_anotasi.csv':('HISTORICAL','cleaned annotation export','content-equivalent cleaned table, not a new independent dataset'),'development_human_clean_92.csv':('HISTORICAL','non-independent helper development','all92 IDs overlap canonical polarity training; prohibited independent development'),'PSEUDOLABEL_FINAL_SELECTED.csv':('HISTORICAL','legacy pseudo final','1451 old predictions; superseded by reproduced revision final'),'uji_akhir_100_LOCKED.xlsx':('HISTORICAL','current-ID snapshot with incomplete annotation','already contains MBG1810, not the original old-ID test'),'uji_akhir_100_anotasi.xlsx':('HISTORICAL','old-ID test annotation snapshot','contains MBG2356; old/current difference verified by ID sets'),'hasil_adjudikasi_hate_speech.xlsx':('CANONICAL','human HS adjudication, separate task','1 confirmed HS/8 not HS/1 RAGU_DOSPEM; no automatic conversion to polarity')}
for name,(status,role,note) in rolemap.items():
 mask=inventory.file_name.eq(name);inventory.loc[mask,'status']=status;inventory.loc[mask,'inferred_role']=role
 for i in inventory.index[mask]:inventory.at[i,'notes']=str(inventory.at[i,'notes'])+' | '+note
inventory.to_excel(p,index=False,sheet_name='inventory')
# Verify canonical master agreement from tables, not file names.
master=pd.read_csv('dataset/dataset_mbg_master_setelah_hs.csv',keep_default_na=False);relevant=pd.read_csv('dataset/2. dataset_mbg_eligible_final.csv',keep_default_na=False);clean=pd.read_csv('dataset/dataset_mbg_cleaned_master.csv',keep_default_na=False);annot=pd.read_csv('dataset/dataset_mbg_untuk_anotasi.csv',keep_default_na=False)
assert master.comment_id.is_unique and set(master.comment_id)==set(relevant.comment_id)
assert dict(zip(master.comment_id,master.text))==dict(zip(relevant.comment_id,relevant.text))
assert set(master.comment_id)<=set(clean.comment_id)
assert dict(zip(clean.comment_id,clean.text))==dict(zip(annot.comment_id,annot.text))
(O/'canonical_source_relationships.json').write_text(json.dumps({'master_relevant_ID_and_exact_text_equal':True,'master_subset_of_cleaned':True,'cleaned_annotation_export_ID_and_text_equal':True},indent=2),encoding='utf-8')
# Extract original paper read-only for provenance, without editing the manuscript.
paper=next(Path('PAPER').glob('*.docx'));z=zipfile.ZipFile(paper);root=E.fromstring(z.read('word/document.xml'));(O/'ORIGINAL_PAPER_EXTRACTED.txt').write_text('\n'.join(''.join(p.itertext()) for p in root.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p')),encoding='utf-8')
# Review-to-output traceability: deferred items must not masquerade as completed experiments.
review=[]
for item,status,evidence in [(1,'PREPARED_WAITING_HUMAN','FINAL_TEST_ADDITIONAL_BLIND.xlsx; current final test preserved'),(2,'PREPARED_WAITING_HUMAN','AUDIT_PSEUDOLABEL_FINAL_150_BLIND.xlsx; no quality estimate before labels'),(3,'COMPLETED','eligibility_threshold_results.csv; two confusion matrices; ELIGIBILITY_ANALYSIS.md'),(4,'DEFERRED_BY_USER_STOP','notebook section16: ablation plan only'),(5,'PREPARATION_ONLY','pseudo threshold counts/class composition; controlled downstream experiments deferred'),(6,'COMPLETED_WITH_LIMITATIONS','leakage_audit.xlsx; near_duplicate_review.xlsx; all11 source videos overlap'),(7,'COMPLETED','data_reconciliation.xlsx; historical136 decomposed; revised flowchart'),(8,'DOCUMENTED_NEEDS_HUMAN_PROVENANCE','ANNOTATION_RELIABILITY.md; guidelines; human authorship/dates confirmation'),(9,'DEFERRED_BY_USER_STOP','notebook bootstrap/McNemar placeholders'),(10,'DEFERRED_BY_USER_STOP','majority baseline included in downstream plan'),(11,'DEFERRED_BY_USER_STOP','end-to-end final evaluation placeholder'),(12,'COMPLETED_COUNTS_ONLY','pseudolabel_threshold_results.csv; confidence is not ground truth'),(13,'DOCUMENTED','fixed notebook helper parameters; downstream tuning remains deferred'),(14,'DEFERRED_BY_USER_STOP','notebook error-analysis categories'),(15,'DEFERRED_NO_PAPER_EDIT','original paper unchanged'),(16,'METHOD_EVIDENCE_PREPARED','notebook/data manifests; paper unchanged'),(17,'EVIDENCE_VISUALS_PREPARED','flowchart,confusion matrices,coverage plots'),(18,'DOCUMENTED_NO_PAPER_EDIT','no model superiority claims'),(19,'DOCUMENTED','source provenance11 videos; nonrepresentative sample; source overlap'),(20,'DEFERRED_NO_PAPER_EDIT','no new conclusions from final models'),(21,'DEFERRED_NO_PAPER_EDIT','journal formatting not changed or externally reverified'),(22,'DEFERRED_NO_PAPER_EDIT','bibliography unchanged')]:review.append({'review_item':item,'status':status,'evidence':evidence})
pd.DataFrame(review).to_excel(O/'REVIEW_REQUIREMENTS_TRACEABILITY.xlsx',index=False)
print('Flowchart, inventory roles, source relationships and review traceability exported')
