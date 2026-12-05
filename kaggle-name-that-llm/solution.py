# Name That LLM: identify which of 18 LLMs wrote each passage.
# Kaggle code competition. Writes /kaggle/working/submission.parquet (id, model).
# Runs offline on CPU in a few minutes. Metric: balanced accuracy, so classes are weighted equally.
import glob
import os
import re

import numpy as np
import pandas as pd
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import balanced_accuracy_score
from sklearn.preprocessing import StandardScaler

INPUT = os.environ.get('NTL_INPUT', '/kaggle/input')
OUT = os.environ.get('NTL_OUT', '/kaggle/working')
VALIDATE = os.environ.get('NTL_VALIDATE', '1') == '1'


def find(name):
    hits = sorted(glob.glob(os.path.join(INPUT, '**', name), recursive=True))
    if not hits:
        raise FileNotFoundError(f'{name} not found under {INPUT}')
    return hits[0]


train = pd.read_csv(find('train.csv'))
test = pd.read_csv(find('test.csv'))
train['text'] = train['text'].fillna('').astype(str)
test['text'] = test['text'].fillna('').astype(str)
print('train', train.shape, 'test', test.shape, 'classes', train['model'].nunique())


def style_features(texts):
    rows = []
    for t in texts:
        words = t.split()
        n_w = max(len(words), 1)
        n_c = max(len(t), 1)
        sents = [s for s in re.split(r'[.!?]+', t) if s.strip()]
        rows.append([
            np.log1p(len(t)),
            np.log1p(n_w),
            n_c / n_w,
            n_w / max(len(sents), 1),
            t.count(',') / n_w,
            t.count(';') / n_w,
            t.count(':') / n_w,
            t.count('—') / n_w,   # em dash
            t.count('–') / n_w,   # en dash
            t.count(' - ') / n_w,
            t.count('!') / n_w,
            t.count('?') / n_w,
            t.count('"') / n_w,
            t.count('“') / n_w,   # curly quotes
            t.count("'") / n_w,
            t.count('’') / n_w,
            t.count('*') / n_w,
            t.count('#') / n_w,
            t.count('\n') / n_w,
            t.count('(') / n_w,
            sum(1 for w in words if w.isupper() and len(w) > 1) / n_w,
            sum(1 for c in t if c.isdigit()) / n_c,
            sum(1 for c in t if ord(c) > 127) / n_c,
            len(set(w.lower() for w in words)) / n_w,
            float(t.strip().endswith('.')),
            float(bool(re.match(r'^\s*[-*\d]', t))),
        ])
    return np.array(rows, dtype=np.float64)


def build_features(fit_texts, apply_texts_list):
    word = TfidfVectorizer(analyzer='word', ngram_range=(1, 2), min_df=2, max_features=200000,
                           sublinear_tf=True, lowercase=True, token_pattern=r"(?u)\b\w+\b|[^\w\s]")
    char = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=3, max_features=300000,
                           sublinear_tf=True, lowercase=False)
    word.fit(fit_texts)
    char.fit(fit_texts)
    scaler = StandardScaler().fit(style_features(fit_texts))
    outs = []
    for texts in apply_texts_list:
        s = csr_matrix(np.clip(scaler.transform(style_features(texts)), -5, 5) * 0.3)
        outs.append(hstack([word.transform(texts), char.transform(texts), s]).tocsr())
    return outs


def fit_predict_proba(X_tr, y_tr, X_ap):
    svc = CalibratedClassifierCV(LinearSVC(C=0.5, class_weight='balanced', max_iter=5000), cv=3, method='sigmoid')
    svc.fit(X_tr, y_tr)
    lr = LogisticRegression(C=20, class_weight='balanced', max_iter=3000, solver='saga')
    lr.fit(X_tr, y_tr)
    assert list(svc.classes_) == list(lr.classes_)
    return svc.classes_, 0.6 * svc.predict_proba(X_ap) + 0.4 * lr.predict_proba(X_ap)


def balanced_argmax(proba, iters=30, lr=0.5):
    """Nudge per-class biases so predicted class counts are closer to uniform.
    Balanced accuracy rewards equal recall per class, and the test set is assumed roughly balanced."""
    logp = np.log(proba + 1e-9)
    bias = np.zeros(proba.shape[1])
    target = proba.shape[0] / proba.shape[1]
    for _ in range(iters):
        counts = np.bincount((logp + bias).argmax(1), minlength=proba.shape[1])
        bias -= lr * np.log((counts + 1) / (target + 1))
    return (logp + bias).argmax(1)


TR_TEXT = train['text'].to_numpy(dtype=object)
TE_TEXT = test['text'].to_numpy(dtype=object)
y = np.asarray(train['model'].to_numpy(dtype=object), dtype=object)
groups = train['prompt_id'].values if 'prompt_id' in train.columns else np.arange(len(train))

if VALIDATE:
    # Hold out whole prompts, as the test set uses unseen prompts.
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)
    tr_idx, va_idx = next(cv.split(train, y, groups))
    X_tr, X_va = build_features(TR_TEXT[tr_idx], [TR_TEXT[tr_idx], TR_TEXT[va_idx]])
    classes, p = fit_predict_proba(X_tr, y[tr_idx], X_va)
    print('holdout balanced accuracy, argmax:', round(balanced_accuracy_score(y[va_idx], classes[p.argmax(1)]), 4))
    print('holdout balanced accuracy, balanced:', round(balanced_accuracy_score(y[va_idx], classes[balanced_argmax(p)]), 4))

X_train, X_test = build_features(TR_TEXT, [TR_TEXT, TE_TEXT])
classes, p_test = fit_predict_proba(X_train, y, X_test)
pred = classes[balanced_argmax(p_test)] if len(test) >= 5 * len(classes) else classes[p_test.argmax(1)]

sub = pd.DataFrame({'id': test['id'].values, 'model': pred})
os.makedirs(OUT, exist_ok=True)
sub.to_parquet(os.path.join(OUT, 'submission.parquet'), index=False)
print(sub.head(), sub.shape)
print(sub['model'].value_counts().to_string())
