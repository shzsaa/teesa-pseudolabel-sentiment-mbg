from pathlib import Path
import csv,json,random
import numpy as np
import matplotlib
matplotlib.use("Agg")
OUT=Path('revision_v2_local')
SEED=42
THRESHOLDS_ELIG=[.30,.35,.40,.45,.50,.55,.60]
def read(name):
 with (OUT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(name,rows):
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def models():
 from sklearn.pipeline import Pipeline
 from sklearn.feature_extraction.text import TfidfVectorizer
 from sklearn.linear_model import LogisticRegression,SGDClassifier
 def pipe(clf):return Pipeline([('tfidf',TfidfVectorizer(lowercase=True,ngram_range=(1,2),min_df=2)),('model',clf)])
 return pipe(LogisticRegression(max_iter=1000,class_weight='balanced',random_state=SEED)),pipe(SGDClassifier(loss='log_loss',class_weight='balanced',random_state=SEED))
def eligibility_oof():
 from sklearn.model_selection import StratifiedKFold,cross_val_predict
 from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score,precision_recall_fscore_support,confusion_matrix
 import matplotlib.pyplot as plt
 rows=read('canonical_eligibility.csv');X=[r['text'] for r in rows];y=np.array([r['eligibility'] for r in rows]);model,_=models();cv=StratifiedKFold(n_splits=5,shuffle=True,random_state=SEED)
 probs=cross_val_predict(model,X,y,cv=cv,method='predict_proba',n_jobs=1);classes=np.unique(y);pe=probs[:,list(classes).index('EXCLUDE')];result=[]
 for t in THRESHOLDS_ELIG:
  pred=np.where(pe>=t,'EXCLUDE','VALID');pr,rc,f1,_=precision_recall_fscore_support(y,pred,labels=['EXCLUDE','VALID'],zero_division=0);cm=confusion_matrix(y,pred,labels=['VALID','EXCLUDE'])
  row={'threshold':t,'Accuracy':accuracy_score(y,pred),'Balanced Accuracy':balanced_accuracy_score(y,pred),'Macro F1':f1_score(y,pred,average='macro'),'Precision EXCLUDE':pr[0],'Recall EXCLUDE':rc[0],'F1 EXCLUDE':f1[0],'Precision VALID':pr[1],'Recall VALID':rc[1],'F1 VALID':f1[1],'predicted EXCLUDE':int(sum(pred=='EXCLUDE')),'predicted VALID':int(sum(pred=='VALID')),'VALID salah ditolak':int(cm[0,1]),'EXCLUDE salah diterima':int(cm[1,0]),'VALID coverage':float(np.mean(pred=='VALID')),'VALID retention':rc[1],'status':'REVISED_CANONICAL_OOF_EXECUTED'};result.append(row)
  if t in [.4,.5]:
   fig,ax=plt.subplots(figsize=(6,5));ax.imshow(cm,cmap='Blues');ax.set_xticks([0,1],['VALID','EXCLUDE']);ax.set_yticks([0,1],['VALID','EXCLUDE']);ax.set(xlabel='Predicted',ylabel='Human actual',title=f'Revised human-only OOF threshold {t:.2f}')
   for (i,j),v in np.ndenumerate(cm):ax.text(j,i,str(v),ha='center',va='center',fontsize=18)
   fig.tight_layout();fig.savefig(OUT/f'eligibility_cm_t{int(t*100):03d}.png',dpi=180);plt.close(fig)
 write('eligibility_threshold_results.csv',result);write('eligibility_oof_predictions.csv',[{'comment_id':r['comment_id'],'actual':a,'prob_EXCLUDE':float(p)} for r,a,p in zip(rows,y,pe)])
 fig,ax=plt.subplots(figsize=(8,5))
 for k in ['Precision EXCLUDE','Recall EXCLUDE','VALID coverage','VALID retention']:ax.plot([r['threshold'] for r in result],[r[k] for r in result],marker='o',label=k)
 ax.set(xlabel='P(EXCLUDE) threshold',ylabel='Rate',ylim=(0,1),title='Revised canonical human-only OOF');ax.legend();fig.tight_layout();fig.savefig(OUT/'eligibility_tradeoff.png',dpi=180);plt.close(fig)
 return result
# Rules retained a priori from original notebook; not selected using final test.
def helper_analysis(eligibility_threshold=.40,polarity_threshold=.60):
 import matplotlib.pyplot as plt
 e=read('canonical_eligibility.csv');p=read('canonical_polarity_training.csv');pool=read('pseudolabel_pool_after_test_reservation.csv');lr,sgd=models();em,_=models();em.fit([r['text'] for r in e],[r['eligibility'] for r in e]);ex=em.predict_proba([r['text'] for r in pool])[:,list(em.classes_).index('EXCLUDE')]
 valid=[dict(r,prob_EXCLUDE=float(v)) for r,v in zip(pool,ex) if v<eligibility_threshold]
 lr.fit([r['text'] for r in p],[r['human_label'] for r in p]);sgd.fit([r['text'] for r in p],[r['human_label'] for r in p]);X=[r['text'] for r in valid];a=lr.predict(X);b=sgd.predict(X);ca=lr.predict_proba(X).max(axis=1);cb=sgd.predict_proba(X).max(axis=1)
 predicted=[dict(r,pred_LR=str(pa),pred_SGD=str(pb),confidence_LR=float(x),confidence_SGD=float(y),confidence_min=float(min(x,y)),model_sepakat=bool(pa==pb),eligibility_pred='VALID') for r,pa,pb,x,y in zip(valid,a,b,ca,cb)];result=[]
 for t in [.6,.7,.8]:
  accepted=[r for r in predicted if r['model_sepakat'] and r['confidence_min']>=t];c=[r['confidence_min'] for r in accepted];result.append({'threshold':t,'accepted_count':len(accepted),'NEGATIF':sum(r['pred_LR']=='NEGATIF' for r in accepted),'POSITIF':sum(r['pred_LR']=='POSITIF' for r in accepted),'acceptance_rate':len(accepted)/len(predicted) if predicted else 0,'mean_confidence':float(np.mean(c)) if c else None,'median_confidence':float(np.median(c)) if c else None,'denominator_valid_pool':len(predicted),'pool_count':len(pool),'acceptance_rate_full_pool':len(accepted)/len(pool) if pool else 0,'status':'REVISED_HELPERS_EXECUTED'})
 selected=[dict(r,pseudo_label=r['pred_LR'],provenance_status='REVISED_HELPERS_EXECUTED') for r in predicted if r['model_sepakat'] and r['confidence_min']>=polarity_threshold]
 write('helper_predictions_REPRODUCED.csv',predicted);write('pseudolabel_threshold_results.csv',result);write('PSEUDOLABEL_FINAL_SELECTED_REPRODUCED.csv',selected)
 fig,ax=plt.subplots(figsize=(8,5));ax.bar([str(r['threshold']) for r in result],[r['accepted_count'] for r in result]);ax.set(xlabel='Minimum confidence',ylabel='Accepted',title='Reproduced LR + SGD coverage; confidence is not ground truth');fig.tight_layout();fig.savefig(OUT/'pseudolabel_threshold_coverage.png',dpi=180);plt.close(fig)
 return result,selected
