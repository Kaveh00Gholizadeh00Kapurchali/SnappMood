from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent

nb = nbf.v4.new_notebook()
cells = []


def md(t):
    cells.append(nbf.v4.new_markdown_cell(t.strip("\n")))


def code(t):
    cells.append(nbf.v4.new_code_cell(t.strip("\n")))


md("""
# مقایسهٔ مدل‌های BERT روی تحلیل احساسات فارسی (اسنپ‌فود)

**اجرای محلی:** JupyterLab را از ریشهٔ پروژه با محیط `.venv` باز کن. نتیجه‌ها در `outputs/local/` ذخیره می‌شوند و نیازی به Google Drive نیست.
**اجرای Colab:** از `Runtime → Change runtime type` یک GPU انتخاب کن. برای استفاده از نتایج قبلی همین پروژه، `T4` را انتخاب کن.
اول `QUICK = True` را در یک نشست تازه امتحان کن؛ برای ادامهٔ آزمایش اصلی `QUICK = False` بگذار و سلول‌ها را از ابتدا اجرا کن. خروجی‌های کامل‌شده از Drive اعتبارسنجی و دوباره استفاده می‌شوند.

نقشهٔ نوت‌بوک:
0. نصب و تنظیمات ← 1. بارگذاری و بررسی داده ← 2. پاک‌سازی (یک‌بار، برای همهٔ مدل‌ها) ← 3. خط پایه (TF-IDF)
← 4. آمار توکنایزرها ← 5. آموزش (مدل × seed) ← 6. بنچمارک سرعت ← 7. جمع‌بندی و آزمون آماری ← 8. تحلیل خطا
""")

md("""
## 0) نصب و تنظیمات

در Jupyter محلی، وابستگی‌ها را طبق `README.md` در محیط مجازی نصب کن؛ خود نوت‌بوک بسته‌ای نصب نمی‌کند.
در Colab، وابستگی‌ها در پوشه‌ای جدا نصب می‌شوند. این بخش را در یک Runtime تازه اجرا کن.
""")
code("""
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

IN_COLAB = (importlib.util.find_spec("google") is not None
            and importlib.util.find_spec("google.colab") is not None)
if IN_COLAB:
    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi is None or subprocess.run([nvidia_smi, "-L"], capture_output=True).returncode != 0:
        raise RuntimeError("Colab: select a GPU in Runtime > Change runtime type, then run again.")
    packages = ["transformers==4.57.6", "datasets==4.8.5", "scikit-learn", "pandas",
                "scipy", "matplotlib", "pyarrow", "psutil", "pyyaml", "safetensors",
                "sentencepiece", "protobuf"]
    accelerate_package = "accelerate==1.12.0"
    pip = [sys.executable, "-m", "pip", "install", "-q"]
    dependency_dir = Path("/content/snappmood_deps")
    marker = dependency_dir / ".installed"
    install_spec = "\\n".join(packages + [accelerate_package])
    if not marker.is_file() or marker.read_text(encoding="utf-8") != install_spec:
        subprocess.run(pip + ["--target", str(dependency_dir), "--upgrade"] + packages, check=True)
        subprocess.run(pip + ["--target", str(dependency_dir), "--upgrade", "--no-deps", accelerate_package], check=True)
        marker.write_text(install_spec, encoding="utf-8")
    if str(dependency_dir) not in sys.path:
        sys.path.insert(0, str(dependency_dir))
    import torch

    if not torch.cuda.is_available():
        raise RuntimeError("Colab: PyTorch cannot access CUDA. Reconnect to a fresh GPU runtime.")
    print("GPU:", torch.cuda.get_device_name(0))
else:
    print("Local Jupyter kernel:", sys.executable)
""")

code("""
import gc, json, re, time, platform
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import transformers, datasets, sklearn

COLAB_OUTPUT_NAME = "bert_snappfood"
if IN_COLAB:
    from google.colab import drive
    my_drive = Path("/content/drive/MyDrive")
    if not my_drive.is_dir():
        try:
            drive.mount("/content/drive")
        except (ValueError, OSError) as error:
            raise RuntimeError("Google Drive connection failed. Check the account and Drive authorization, then rerun this cell.") from error
    if not my_drive.is_dir():
        raise RuntimeError("MyDrive is not mounted; training was not started.")
    OUT = my_drive / COLAB_OUTPUT_NAME
    CKPT = Path("/content/ckpt")            # چک‌پوینت‌های سنگین روی دیسک محلی (نه Drive)
else:
    project_root = Path.cwd().resolve()
    if not (project_root / "scripts" / "build_nb.py").is_file():
        raise RuntimeError("Open the notebook from the SnappMood project root (see README.md).")
    OUT = project_root / "outputs" / "local"
    CKPT = project_root / "ckpt" / "local"

# ---------- تنظیمات آزمایش (همهٔ مدل‌ها دقیقاً یکسان) ----------
QUICK = True            # True = فقط تست سلامت مسیر؛ اعدادش را در گزارش نیاور
MAX_LEN = 128
LR = 2e-5
EPOCHS = 3
BATCH = 32
SEEDS = [42, 43, 44]
TRAIN_LIMIT = None      # اگر زمان کم است مثلاً 20000 بگذار (برای همهٔ مدل‌ها یکسان)

MODELS = {
    "ParsBERT":     "HooshvareLab/bert-fa-base-uncased",
    "mBERT":        "google-bert/bert-base-multilingual-cased",
    "DistilmBERT":  "distilbert/distilbert-base-multilingual-cased",
    "XLM-R":        "FacebookAI/xlm-roberta-base",
    # اختیاری (برای مدل پنجم، علامت # را بردار):
    # "FaBERT":     "sbunlp/fabert",
}

if QUICK:
    SEEDS, EPOCHS = [42], 1
    SPLIT_LIMIT = {"train": 2000, "validation": 500, "test": 1000}
else:
    SPLIT_LIMIT = {"train": TRAIN_LIMIT, "validation": None, "test": None}

RUN = "quick" if QUICK else "full"
RUN_DIR = OUT / RUN
RUN_DIR.mkdir(parents=True, exist_ok=True)

LABELS = ["HAPPY", "SAD"]                    # HAPPY=0 (مثبت) ، SAD=1 (منفی)
L2I = {l: i for i, l in enumerate(LABELS)}
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

ENV = {
    "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "CPU",
    "python": platform.python_version(),
    "torch": torch.__version__, "transformers": transformers.__version__,
    "datasets": datasets.__version__, "sklearn": sklearn.__version__,
    "config": dict(MAX_LEN=MAX_LEN, LR=LR, EPOCHS=EPOCHS, BATCH=BATCH, SEEDS=SEEDS,
                   TRAIN_LIMIT=TRAIN_LIMIT, QUICK=QUICK, models=MODELS),
}
print(f"Device: {ENV['gpu']} | Outputs: {RUN_DIR}")
env_path = RUN_DIR / "env.json"
if IN_COLAB and list(RUN_DIR.glob("result_*.json")):
    if not env_path.is_file():
        raise RuntimeError("Existing results have no env.json. Use another COLAB_OUTPUT_NAME.")
    previous_env = json.loads(env_path.read_text(encoding="utf-8"))
    if any(previous_env.get(key) != ENV[key] for key in ("gpu", "config", "transformers", "datasets")):
        raise RuntimeError("Existing results use a different GPU, config, or library version. Match the previous run or use another COLAB_OUTPUT_NAME.")
else:
    env_path.write_text(json.dumps(ENV, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(ENV, indent=2, ensure_ascii=False))
""")

md("""
## 1) بارگذاری و بررسی داده

اینجا فقط **نگاه** می‌کنیم؛ هیچ چیزی را تغییر نمی‌دهیم. اعداد این بخش مستقیم وارد بخش «داده» در گزارش می‌شوند.
""")
code("""
from datasets import load_dataset

raw = load_dataset("ParsiAI/snappfood-sentiment-analysis")
dfs = {s: raw[s].to_pandas()[["comment", "label"]] for s in ["train", "validation", "test"]}

for s, df in dfs.items():
    print(f"{s:10s} n={len(df):6d}  labels={df.label.value_counts().to_dict()}  "
          f"chars(mean/median/max)={df.comment.str.len().mean():.0f}/{df.comment.str.len().median():.0f}/{df.comment.str.len().max()}  "
          f"dup_inside={df.comment.duplicated().sum()}")

train_texts = set(dfs["train"].comment)
for s in ["validation", "test"]:
    print(f"{s}: متن‌هایی که عیناً در train هم هستند = {dfs[s].comment.isin(train_texts).sum()}")
print("test ∩ validation =", dfs["test"].comment.isin(set(dfs["validation"].comment)).sum())

conf = dfs["train"].groupby("comment").label.nunique()
print("متن‌های train با برچسب‌های متناقض:", int((conf > 1).sum()))

print("\\n--- ۵ نمونه از هر کلاس (با چشم بخوان!) ---")
for lab in LABELS:
    print(f"[{lab}]")
    for t in dfs["train"][dfs["train"].label == lab].comment.sample(5, random_state=1):
        print("  •", t[:150])
""")

md("""
## 2) پاک‌سازی — یک بار، برای همهٔ مدل‌ها

- نرمال‌سازی ساده (ي/ك عربی، کشیده، اعراب، ارقام، حروف تکراری مثل «افتضاااااح»).
- حذف تکراری‌های داخل هر بخش و متن‌هایی که برچسب متناقض دارند.
- حذف نمونه‌های validation/test که عیناً در train (یا test در validation) هستند ← **نشت داده** را می‌بندد.

خروجی این سلول (`data_report.json`) را در گزارش بیاور. **بعد از دیدن نتیجهٔ Test این سلول را دست نزن.**
""")
code("""
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

def normalize(t: str) -> str:
    t = t.replace("ي", "ی").replace("ك", "ک").replace("ـ", "")
    t = re.sub(r"[\\u064B-\\u065F\\u0670]", "", t)              # اعراب
    t = t.translate(DIGITS)                                    # ارقام فارسی/عربی ← لاتین
    t = re.sub(r"([\\u0600-\\u06FF])\\1{2,}", r"\\1", t)         # «خیییلی» ← «خیلی»
    t = re.sub(r"\\s+", " ", t).strip()
    return t

report = {"before": {s: len(d) for s, d in dfs.items()}}
clean = {}
for s, df in dfs.items():
    df = df.copy()
    df["comment"] = df.comment.map(normalize)
    df = df[df.comment.str.len() > 0]
    bad = df.groupby("comment").label.nunique()
    conflicting = set(bad[bad > 1].index)
    report[f"{s}_conflicting_texts_dropped"] = len(conflicting)
    df = df[~df.comment.isin(conflicting)]
    n0 = len(df)
    df = df.drop_duplicates("comment")
    report[f"{s}_dup_inside_dropped"] = n0 - len(df)
    clean[s] = df.reset_index(drop=True)

for s, ref in [("validation", ["train"]), ("test", ["train", "validation"])]:
    seen = set().union(*[set(clean[r].comment) for r in ref])
    mask = clean[s].comment.isin(seen)
    report[f"{s}_leak_dropped"] = int(mask.sum())
    clean[s] = clean[s][~mask].reset_index(drop=True)

# زیرنمونه‌گیری (برای QUICK یا TRAIN_LIMIT) — بعد از پاک‌سازی و با seed ثابت
for s, n in SPLIT_LIMIT.items():
    if n and len(clean[s]) > n:
        clean[s] = clean[s].sample(n, random_state=0).reset_index(drop=True)

report["after"] = {s: len(d) for s, d in clean.items()}
report["label_balance_after"] = {s: d.label.value_counts().to_dict() for s, d in clean.items()}
(RUN_DIR / "data_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
train_df, val_df, test_df = clean["train"], clean["validation"], clean["test"]
""")

md("""
## 3) خط پایه: TF-IDF + رگرسیون لجستیک

بدون این عدد نمی‌شود گفت BERT «چقدر» ارزش دارد. چند ثانیه روی CPU طول می‌کشد.
مقدار `C` فقط روی validation انتخاب می‌شود.
""")
code("""
from inspect import signature

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

def scores(y_true, y_pred):
    return {"accuracy": accuracy_score(y_true, y_pred),
            "macro_f1": f1_score(y_true, y_pred, average="macro")}

y_tr, y_va, y_te = (d.label.map(L2I).values for d in (train_df, val_df, test_df))
vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
X_tr, X_va, X_te = vec.fit_transform(train_df.comment), vec.transform(val_df.comment), vec.transform(test_df.comment)

supports_alpha = "alpha" in signature(LogisticRegression).parameters

def fit_logistic(c_value):
    regularization = {"alpha": 1 / c_value} if supports_alpha else {"C": c_value}
    return LogisticRegression(max_iter=2000, **regularization).fit(X_tr, y_tr)

best = max(((C, f1_score(y_va, fit_logistic(C).predict(X_va), average="macro"))
            for C in [0.5, 1, 4, 16]), key=lambda x: x[1])
clf = fit_logistic(best[0])
p_te = clf.predict(X_te)
res = {"model": "TFIDF-LR", "seed": 0, "val_macro_f1": best[1], **{f"test_{k}": v for k, v in scores(y_te, p_te).items()}}
(RUN_DIR / "result_TFIDF-LR_seed0.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
pd.DataFrame({"comment": test_df.comment, "label": test_df.label,
              "pred": [LABELS[i] for i in p_te]}).to_csv(RUN_DIR / "pred_TFIDF-LR_seed0.csv", index=False, encoding="utf-8-sig")
print("C =", best[0]); print(res)
""")

md("""
## 4) توکنایزرها: هر مدل متن فارسی را به چند تکه می‌شکند؟

مدلی که کلمات فارسی را ریزتر خُرد کند، برای همان نظر **توکن بیشتری** می‌سازد ← کندتر است و بیشتر هم بریده می‌شود
(حتی اگر معماری‌اش سبک باشد!). این یک متغیر مخدوش‌کنندهٔ مهم برای مقایسهٔ سرعت و کیفیت است.
""")
code("""
from transformers import AutoTokenizer

rows = []
words = test_df.comment.str.split().str.len()
for name, mid in MODELS.items():
    tok = AutoTokenizer.from_pretrained(mid)
    n_tok = np.array([len(x) for x in tok(test_df.comment.tolist(), add_special_tokens=True)["input_ids"]])
    rows.append({"model": name, "vocab_size": tok.vocab_size,
                 "tokens_per_comment_mean": n_tok.mean(), "tokens_p95": np.percentile(n_tok, 95),
                 f"pct_truncated_at_{MAX_LEN}": 100 * (n_tok > MAX_LEN).mean(),
                 "tokens_per_word": n_tok.sum() / words.sum()})
tok_stats = pd.DataFrame(rows).round(2)
tok_stats.to_csv(RUN_DIR / "token_stats.csv", index=False)
tok_stats
""")

md("""
## 5) آموزش: هر مدل × هر seed

- هر ترکیب مدل و seed پس از اتمام روی Drive ذخیره می‌شود. بعد از قطع Colab، همین حالت و مسیر را نگه دار و از بخش ۰ دوباره اجرا کن؛ فقط ترکیب‌های ناتمام آموزش می‌بینند.
- زمان آموزش به‌خاطر GPUهای متفاوت Colab فقط **در همان نشست** قابل مقایسه است؛ برای سرعت از بخش ۶ استفاده می‌کنیم.
""")
code("""
from datasets import Dataset
from transformers import (AutoModelForSequenceClassification, DataCollatorWithPadding,
                          Trainer, TrainingArguments, set_seed)

def compute_metrics(p):
    logits, labels = p
    return scores(labels, logits.argmax(-1))

def to_ds(df, tok):
    d = Dataset.from_dict({"comment": df.comment.tolist(), "labels": df.label.map(L2I).tolist()})
    return d.map(lambda b: tok(b["comment"], truncation=True, max_length=MAX_LEN), batched=True, remove_columns=["comment"])

class OrderedEvaluationTrainer(Trainer):
    def _get_eval_sampler(self, eval_dataset):
        if self.args.world_size != 1:
            raise ValueError("Ordered evaluation requires a single device.")
        return torch.utils.data.SequentialSampler(eval_dataset)

def saved_run(name, seed, folder=None):
    folder = RUN_DIR if folder is None else folder
    tag = f"{name}_seed{seed}"
    res_path = folder / f"result_{tag}.json"
    if not res_path.exists():
        return False
    result = json.loads(res_path.read_text(encoding="utf-8"))
    pred_path = folder / f"pred_{tag}.csv"
    if not pred_path.exists():
        raise ValueError(f"Missing predictions for {tag}; use a new output folder.")
    saved = pd.read_csv(pred_path, keep_default_na=False)
    if (result.get("model") != name or result.get("seed") != seed
            or (IN_COLAB and result.get("gpu") != ENV["gpu"])
            or saved["comment"].tolist() != test_df.comment.tolist()
            or saved["label"].tolist() != test_df.label.tolist()
            or not np.isclose(accuracy_score(saved["label"], saved["pred"]), result["test_accuracy"])
            or not np.isclose(f1_score(saved["label"], saved["pred"], average="macro"), result["test_macro_f1"])):
        raise ValueError(f"Inconsistent saved predictions for {tag}; use a new output folder.")
    return True

def run_one(name, model_id, seed):
    tag = f"{name}_seed{seed}"
    res_path = RUN_DIR / f"result_{tag}.json"
    set_seed(seed)
    tok = AutoTokenizer.from_pretrained(model_id)
    ds = {"train": to_ds(train_df, tok), "val": to_ds(val_df, tok), "test": to_ds(test_df, tok)}
    model = AutoModelForSequenceClassification.from_pretrained(
        model_id, num_labels=2, id2label=dict(enumerate(LABELS)), label2id=L2I)
    args = TrainingArguments(
        output_dir=str(CKPT / RUN / tag), learning_rate=LR, num_train_epochs=EPOCHS,
        per_device_train_batch_size=BATCH, per_device_eval_batch_size=64,
        warmup_ratio=0.1, weight_decay=0.01, fp16=(DEVICE == "cuda"), group_by_length=True,
        eval_strategy="epoch", save_strategy="epoch", load_best_model_at_end=True,
        metric_for_best_model="macro_f1", greater_is_better=True, save_total_limit=1,
        seed=seed, data_seed=seed, report_to="none", logging_steps=200,
    )
    trainer = OrderedEvaluationTrainer(model=model, args=args, train_dataset=ds["train"], eval_dataset=ds["val"],
                                       data_collator=DataCollatorWithPadding(tok), compute_metrics=compute_metrics)
    t0 = time.perf_counter()
    trainer.train()
    train_min = (time.perf_counter() - t0) / 60
    val = trainer.evaluate(ds["val"])
    out = trainer.predict(ds["test"])
    if not np.array_equal(out.label_ids, y_te):
        raise ValueError(f"Prediction order does not match test data for {tag}.")
    prob = torch.softmax(torch.tensor(out.predictions, dtype=torch.float32), -1).numpy()
    pred = prob.argmax(-1)
    sc = scores(out.label_ids, pred)
    n_params = sum(p.numel() for p in model.parameters())
    n_emb = model.get_input_embeddings().weight.numel()
    res = {"model": name, "seed": seed, "val_macro_f1": val["eval_macro_f1"],
           "test_accuracy": sc["accuracy"], "test_macro_f1": sc["macro_f1"],
           "train_minutes": round(train_min, 2), "params_M": round(n_params / 1e6, 1),
           "non_embedding_params_M": round((n_params - n_emb) / 1e6, 1),
           "gpu": ENV["gpu"], "log_history": trainer.state.log_history}
    pred_path = RUN_DIR / f"pred_{tag}.csv"
    pred_tmp = pred_path.with_suffix(".csv.tmp")
    res_tmp = res_path.with_suffix(".json.tmp")
    pd.DataFrame({"comment": test_df.comment, "label": test_df.label,
                  "pred": [LABELS[i] for i in pred], "p_SAD": prob[:, 1].round(4)}
                 ).to_csv(pred_tmp, index=False, encoding="utf-8-sig")
    pred_tmp.replace(pred_path)
    res_tmp.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    res_tmp.replace(res_path)
    print({key: res[key] for key in ["test_accuracy", "test_macro_f1", "train_minutes"]}, flush=True)
    del trainer, model; gc.collect()
    if DEVICE == "cuda": torch.cuda.empty_cache()
    return res

pending = []
for seed in SEEDS:
    for name, model_id in MODELS.items():
        if saved_run(name, seed):
            print(f"skip (قبلاً تمام شده): {name}_seed{seed}", flush=True)
        else:
            pending.append((name, model_id, seed))
total_runs = len(SEEDS) * len(MODELS)
completed_runs = total_runs - len(pending)
print(f"Completed: {completed_runs}/{total_runs}; remaining: {len(pending)}", flush=True)
for index, (name, model_id, seed) in enumerate(pending, start=completed_runs + 1):
    print(f"[{index}/{total_runs}] Training {name}_seed{seed}", flush=True)
    run_one(name, model_id, seed)
    print(f"Saved to {RUN_DIR} ({index}/{total_runs})", flush=True)
""")

md("""
## 6) بنچمارک سرعت (جدا از آموزش)

سرعت به **وزن‌های فاین‌تیون‌شده** بستگی ندارد، فقط به معماری و طول توکن‌ها. پس با مدل پایه می‌سنجیم:
گرم‌کردن، `synchronize`، چند تکرار و **میانه**. دو عدد: تأخیر یک نظر تنها (batch=1) و توان عملیاتی (batch=64).
همهٔ مدل‌ها را در **همین نشست** و پشت سر هم اجرا کن.
""")
code("""
from transformers import AutoModelForSequenceClassification

@torch.inference_mode()
def bench(model_id, texts, bs, reps):
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForSequenceClassification.from_pretrained(model_id, num_labels=2).to(DEVICE).eval()
    if DEVICE == "cuda": model = model.half()
    batches = [tok(texts[i:i + bs], truncation=True, max_length=MAX_LEN, padding=True, return_tensors="pt").to(DEVICE)
               for i in range(0, len(texts), bs)]
    sync = torch.cuda.synchronize if DEVICE == "cuda" else (lambda: None)
    for b in batches[:5]: model(**b)                       # warm-up
    times = []
    for _ in range(reps):
        sync(); t0 = time.perf_counter()
        for b in batches: model(**b)
        sync(); times.append(time.perf_counter() - t0)
    del model; gc.collect()
    if DEVICE == "cuda": torch.cuda.empty_cache()
    return float(np.median(times)) / len(texts)             # ثانیه به‌ازای هر نظر

N = 64 if QUICK else 512
texts = test_df.comment.tolist()[:N]
reps = 2 if QUICK else 5
rows = []
for name, mid in MODELS.items():
    lat1 = bench(mid, texts[:min(N, 100)], 1, reps) * 1000
    thr = 1 / bench(mid, texts, 64, reps)
    rows.append({"model": name, "latency_ms_bs1": round(lat1, 2), "throughput_comments_per_s_bs64": round(thr, 1)})
    print(rows[-1])
speed = pd.DataFrame(rows)
speed.to_csv(RUN_DIR / "speed.csv", index=False)
speed
""")

md("## 7) جمع‌بندی: میانگین ± انحراف معیار، نمودار، آزمون آماری")
code("""
import matplotlib.pyplot as plt
from scipy.stats import binomtest

res = pd.DataFrame([json.loads(p.read_text(encoding="utf-8")) for p in RUN_DIR.glob("result_*.json")]).drop(columns=["log_history"], errors="ignore")
agg = (res.groupby("model")
          .agg(n_seeds=("seed", "count"),
               acc_mean=("test_accuracy", "mean"), acc_std=("test_accuracy", "std"),
               f1_mean=("test_macro_f1", "mean"), f1_std=("test_macro_f1", "std"),
               train_min=("train_minutes", "mean"), params_M=("params_M", "first"),
               non_emb_params_M=("non_embedding_params_M", "first"))
          .reset_index())
final = (agg.merge(speed, on="model", how="left").merge(tok_stats[["model", "tokens_per_word"]], on="model", how="left")
            .sort_values("f1_mean", ascending=False).round(4))
final.to_csv(RUN_DIR / "summary.csv", index=False)
display(final)

# --- نمودار: میانگین ± std و نقطه‌های هر seed ---
order = final.model.tolist()
fig, ax = plt.subplots(figsize=(7, 4))
for i, m in enumerate(order):
    r = res[res.model == m]
    ax.errorbar(i, r.test_macro_f1.mean(), yerr=(r.test_macro_f1.std() if len(r) > 1 else 0), fmt="o", capsize=5, color="C0")
    ax.scatter([i] * len(r), r.test_macro_f1, color="gray", alpha=.6, s=12, zorder=3)
ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=20); ax.set_ylabel("Test Macro-F1")
ax.set_title("Mean ± std over seeds (gray = individual runs)"); plt.tight_layout()
plt.savefig(RUN_DIR / "f1_by_model.png", dpi=200); plt.show()

# --- آزمون مک‌نمار (دقیق) روی پیش‌بینی‌های جفت‌شده، به‌ازای هر seed ---
def load_pred(m, s): return pd.read_csv(RUN_DIR / f"pred_{m}_seed{s}.csv", keep_default_na=False)
mc = []
names = [m for m in MODELS]
for s in SEEDS:
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = load_pred(a, s), load_pred(b, s)
            ca, cb = (A.pred == A.label), (B.pred == B.label)
            n_ab, n_ba = int((ca & ~cb).sum()), int((~ca & cb).sum())
            p = binomtest(n_ab, n_ab + n_ba, 0.5).pvalue if n_ab + n_ba else 1.0
            mc.append({"seed": s, "A": a, "B": b, "A_right_B_wrong": n_ab, "A_wrong_B_right": n_ba, "p_value": round(p, 4)})
mcnemar = pd.DataFrame(mc); mcnemar.to_csv(RUN_DIR / "mcnemar.csv", index=False)
print("اگر p>0.05 در اکثر seedها ← «تفاوت معنادار نیست»؛ ادعای برتری نکن.")
mcnemar
""")

md("""
## 8) تحلیل خطا

برای هر مدل (seed اول) ماتریس درهم‌ریختگی؛ سپس نمونه‌هایی که **همهٔ مدل‌ها** غلط زده‌اند (احتمالاً برچسب نویزی/مبهم)
و نمونه‌هایی که مدل‌ها **اختلاف نظر** دارند (جای تفاوت واقعی مدل‌ها). فایل‌های CSV را باز کن و ستون `my_category` را با دست پر کن
(مثلاً: نفی / احساس ترکیبی / کنایه / غلط املایی-عامیانه / برچسب مشکوک / سایر).
""")
code("""
from sklearn.metrics import ConfusionMatrixDisplay

s0 = SEEDS[0]
wide = None
for m in MODELS:
    d = load_pred(m, s0).rename(columns={"pred": f"pred_{m}"})[["comment", "label", f"pred_{m}"]]
    wide = d if wide is None else wide.merge(d, on=["comment", "label"], validate="one_to_one")
pcols = [f"pred_{m}" for m in MODELS]
wide["n_wrong"] = sum((wide[c] != wide.label).astype(int) for c in pcols)
wide["has_negation"] = wide.comment.str.contains(r"نبود|نیست|نداشت|نکرد|نشد|نمیشه|نمی‌شه")
wide["has_contrast"] = wide.comment.str.contains(r"ولی|اما|فقط|متاسفانه|متأسفانه|البته")

fig, axes = plt.subplots(1, len(MODELS), figsize=(3.6 * len(MODELS), 3.4))
for ax, m in zip(np.atleast_1d(axes), MODELS):
    ConfusionMatrixDisplay.from_predictions(wide.label, wide[f"pred_{m}"], labels=LABELS, ax=ax, colorbar=False)
    ax.set_title(m)
plt.tight_layout(); plt.savefig(RUN_DIR / "confusion_matrices.png", dpi=200); plt.show()

k = len(MODELS)
all_wrong = wide[wide.n_wrong == k].assign(my_category="")
disagree = wide[(wide.n_wrong > 0) & (wide.n_wrong < k)].assign(my_category="")
all_wrong.sample(min(50, len(all_wrong)), random_state=0).to_csv(RUN_DIR / "errors_all_models_wrong.csv", index=False, encoding="utf-8-sig")
disagree.sample(min(50, len(disagree)), random_state=0).to_csv(RUN_DIR / "errors_disagreement.csv", index=False, encoding="utf-8-sig")
print(f"همه غلط: {len(all_wrong)} ({100*len(all_wrong)/len(wide):.1f}%) | اختلاف نظر: {len(disagree)} ({100*len(disagree)/len(wide):.1f}%)")

# نرخ خطا بر حسب الگوی زبانی
tab = []
for flag in ["has_negation", "has_contrast"]:
    for val in [False, True]:
        sub = wide[wide[flag] == val]
        row = {"flag": flag, "value": val, "n": len(sub)}
        row.update({m: round(100 * (sub[f"pred_{m}"] != sub.label).mean(), 1) for m in MODELS})
        tab.append(row)
err_by_pattern = pd.DataFrame(tab); err_by_pattern.to_csv(RUN_DIR / "error_rate_by_pattern.csv", index=False)
err_by_pattern
""")

md("""
## پایان
همهٔ خروجی‌ها در پوشهٔ `RUN_DIR` هستند (در Jupyter محلی، زیر `outputs/local/`): `summary.csv`، `mcnemar.csv`، `token_stats.csv`، `speed.csv`،
`data_report.json`، `env.json`، نمودارها و فایل‌های خطا.
**اگر `QUICK=True` بودی: همین‌جا بایست، `QUICK=False` کن و از سلول ۰ دوباره اجرا کن.**
""")

nb["cells"] = cells
nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                  "accelerator": "GPU", "colab": {"provenance": []}}
nbf.write(nb, str(ROOT / "bert_snappfood_comparison.ipynb"))
print("ok", len(cells))
