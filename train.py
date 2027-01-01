import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
import json, re, argparse, shutil
from pathlib import Path
from urllib.request import urlopen
import joblib, numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import precision_recall_fscore_support, average_precision_score, brier_score_loss, confusion_matrix

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"
URL="https://huggingface.co/datasets/srujansrutha/jobkavach-india-job-scams/resolve/main/"

def fetch(name):
    path=DATA/name
    if not path.exists():
        print("Downloading",name,flush=True)
        with urlopen(URL+name,timeout=90) as response, path.with_suffix(".part").open("wb") as out:
            shutil.copyfileobj(response,out)
        path.with_suffix(".part").replace(path)
    return path

def read_messages(path):
    rows=[]
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip(): continue
        d=json.loads(line)
        msg=d.get("message") or d.get("text")
        label=d.get("verdict")
        for k in ("gold","label","target","output","completion","answer","response","expected","labels"):
            v=d.get(k)
            if isinstance(v,str) and v.startswith("{"): v=json.loads(v)
            if isinstance(v,dict): label=label or v.get("verdict")
            elif isinstance(v,str): label=label or v
        if not msg or label not in ("scam","suspicious","legit"):
            raise ValueError(f"Check {path.name} format: {list(d)}")
        if label!="suspicious": rows.append((msg,int(label=="scam"),str(d.get("source","other"))))
    return pd.DataFrame(rows,columns=["text","y","source"])

def clean(df):
    df=df.copy()
    df["text"]=df.text.str.replace(r"\s+"," ",regex=True).str.strip()
    df["key"]=df.text.str.lower().str.replace(r"[\W_]+"," ",regex=True).str.strip()
    return df[(df.key.str.len()>5)&(df.groupby("key").y.transform("nunique")==1)].drop_duplicates("key")

def split(df,size):
    return train_test_split(df,test_size=size,random_state=42,stratify=df.y)

def metrics(y,p):
    a,b,c,_=precision_recall_fscore_support(y,p>=.5,average="binary",zero_division=0)
    return dict(n=len(y),precision=float(a),recall=float(b),F1=float(c),
                AP=float(average_precision_score(y,p)) if sum(y) else None,
                Brier=float(brier_score_loss(y,p)),matrix=confusion_matrix(y,p>=.5,labels=[0,1]).tolist())

def train(india=False):
    if india:
        pool=clean(read_messages(fetch("train_raw.jsonl")))
        test=clean(read_messages(fetch("test.jsonl")))
        pool=pool[~pool.key.isin(test.key)]
        source="JobKavach"
    else:
        df=pd.read_csv(DATA/"fake_job_postings.csv",low_memory=False)
        text=df[["title","company_profile","description","requirements","benefits"]].fillna("").agg(" ".join,axis=1)
        pool,test=split(clean(pd.DataFrame(dict(text=text,y=df.fraudulent,source="EMSCAD"))),.2)
        source="EMSCAD"
    fit,rest=split(pool,.30)
    cal,val=split(rest,.5)
    vec=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,min_df=2,max_df=.98,max_features=60000,strip_accents="unicode")
    X=vec.fit_transform(fit.text)
    C,V,T=[vec.transform(d.text) for d in (cal,val,test)]
    candidates={}
    scores={}
    for name,clf in [("Logistic regression",LogisticRegression(max_iter=1000,class_weight="balanced",random_state=42)),
                     ("Linear SVM",LinearSVC(class_weight="balanced",random_state=42,max_iter=5000))]:
        clf.fit(X,fit.y)
        scale=LogisticRegression(C=100,max_iter=1000).fit(clf.decision_function(C)[:,None],cal.y)
        p=scale.predict_proba(clf.decision_function(V)[:,None])[:,1]
        scores[name]=metrics(val.y,p)
        candidates[name]=(clf,scale)
        print(name,scores[name],flush=True)
    best=max(scores,key=lambda k:(scores[k]["F1"],-scores[k]["Brier"]))
    clf,scale=candidates[best]
    p=scale.predict_proba(clf.decision_function(T)[:,None])[:,1]
    baseline=candidates["Logistic regression"][0].predict_proba(T)[:,1]
    report=dict(dataset=source,selected=best,fit=len(fit),calibration=len(cal),validation=scores,
                test=metrics(test.y,p),original_method=metrics(test.y,baseline),
                sources={k:metrics(test.y[m],p[m]) for k in test.source.unique() for m in [(test.source==k).to_numpy()]})
    print(report,flush=True)
    joblib.dump((vec,clf,scale,report),ROOT/"lens.tmp",compress=3)
    (ROOT/"lens.tmp").replace(ROOT/("india.joblib" if india else "lens.joblib"))
    (ROOT/("india-results.json" if india else "results.json")).write_text(json.dumps(report,indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--india",action="store_true")
    train(parser.parse_args().india)
