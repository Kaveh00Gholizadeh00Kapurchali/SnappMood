import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parent.parent
FULL = ROOT / "outputs" / "full"
LABELS = ("HAPPY", "SAD")
SEEDS = (42, 43, 44)
BOOTSTRAPS = 2000
RANDOM_SEED = 20261220


def macro_f1(actual, predicted, weights):
    scores = []
    for label in LABELS:
        truth = actual == label
        guess = predicted == label
        true_positive = np.sum(weights * (truth & guess), axis=-1)
        denominator = np.sum(weights * truth, axis=-1) + np.sum(weights * guess, axis=-1)
        scores.append(np.divide(2 * true_positive, denominator, out=np.zeros_like(true_positive, dtype=float),
                                where=denominator != 0))
    return np.mean(scores, axis=0)


def read_prediction(path, ids, labels):
    frame = pd.read_csv(path, dtype={"sample_id": str}, keep_default_na=False)
    if frame.sample_id.tolist() != ids or frame.label.tolist() != labels:
        raise ValueError(f"Misaligned predictions: {path}")
    if not set(frame.pred).issubset(set(LABELS) | {"INVALID"}):
        raise ValueError(f"Invalid prediction encoding: {path}")
    return frame


def paired_comparison(actual, baseline, candidate):
    generator = np.random.default_rng(RANDOM_SEED)
    observed = np.mean([macro_f1(actual, new, np.ones(len(actual))) -
                        macro_f1(actual, old, np.ones(len(actual)))
                        for old, new in zip(baseline, candidate)])
    differences = []
    remaining = BOOTSTRAPS
    while remaining:
        size = min(50, remaining)
        weights = generator.multinomial(len(actual), np.full(len(actual), 1 / len(actual)), size=size)
        values = np.mean([macro_f1(actual, new, weights) - macro_f1(actual, old, weights)
                          for old, new in zip(baseline, candidate)], axis=0)
        differences.extend(values)
        remaining -= size
    old_correct = baseline[0] == actual
    new_correct = candidate[0] == actual
    old_only = int(np.sum(old_correct & ~new_correct))
    new_only = int(np.sum(~old_correct & new_correct))
    discordant = old_only + new_only
    return {"delta": float(observed), "ci": np.percentile(differences, [2.5, 97.5]).tolist(),
            "baseline_only": old_only, "candidate_only": new_only,
            "p": float(binomtest(old_only, discordant).pvalue) if discordant else 1.0}


def holm(results):
    order = sorted(range(len(results)), key=lambda index: results[index]["p"])
    previous = 0.0
    for rank, index in enumerate(order):
        previous = max(previous, min(1.0, (len(order) - rank) * results[index]["p"]))
        results[index]["p_holm"] = previous


def percent(value):
    return f"{100 * value:.2f}"


def main():
    reference = pd.read_csv(FULL / "bert" / "pred_ParsBERT_seed42.csv", keep_default_na=False)
    ids = reference.comment.map(lambda comment: hashlib.sha256(comment.encode("utf-8")).hexdigest()).tolist()
    labels = reference.label.tolist()
    if len(ids) != 9025 or len(set(ids)) != len(ids) or not set(labels).issubset(LABELS):
        raise ValueError("Invalid reference test data")
    actual = np.asarray(labels)
    attention = {model: [read_prediction(FULL / "attention" / f"pred_{model}_seed{seed}.csv", ids, labels)
                         for seed in SEEDS] for model in ("MeanPool", "SelfAttention")}
    rag = {model: read_prediction(FULL / "rag" / "test" / f"pred_{model}.csv", ids, labels)
           for model in ("NoRetrieval", "BM25", "Dense", "Hybrid")}
    rag_summary = json.loads((FULL / "rag" / "test" / "rag_summary.json").read_text(encoding="utf-8"))
    rag_index = json.loads((FULL / "rag" / "test" / "rag_index.json").read_text(encoding="utf-8"))
    attention_summary = pd.read_csv(FULL / "attention" / "attention_summary.csv").set_index("model")
    bert_summary = pd.read_csv(FULL / "bert" / "summary.csv")
    names = ["SelfAttention در برابر MeanPool"] + [f"{name} در برابر NoRetrieval"
                                                     for name in ("BM25", "Dense", "Hybrid")]
    comparisons = [paired_comparison(actual, [frame.pred.to_numpy() for frame in attention["MeanPool"]],
                                     [frame.pred.to_numpy() for frame in attention["SelfAttention"]])]
    comparisons += [paired_comparison(actual, [rag["NoRetrieval"].pred.to_numpy()], [rag[name].pred.to_numpy()])
                    for name in ("BM25", "Dense", "Hybrid")]
    holm(comparisons)
    lines = ["# تحلیل نتایج کامل SnappMood", "",
             "این تحلیل فقط از خروجی‌های کامل استفاده می‌کند. هر مقایسه بر اساس ۹۰۲۵ نظر آزمون "
             "هم‌ردیف با پیش‌بینی BERT انجام شد؛ اجرای کد در صورت اختلاف ترتیب یا برچسب متوقف می‌شود.", "",
             "## عملکرد و زمان", "",
             "| مدل | اجرا | دقت ٪ | Macro-F1 ٪ | F1 مثبت ٪ | F1 منفی ٪ | میانهٔ تأخیر ms | صدک ۹۵ تأخیر ms |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for model, frames in attention.items():
        class_scores = []
        for label in LABELS:
            class_scores.append(np.mean([float(2 * np.sum((actual == label) & (frame.pred.to_numpy() == label)) /
                                               (np.sum(actual == label) + np.sum(frame.pred.to_numpy() == label)))
                                         for frame in frames]))
        row = attention_summary.loc[model]
        lines.append(f"| {model} | ۳ seed | {percent(row.acc_mean)} | {percent(row.f1_mean)} ± "
                     f"{percent(row.f1_std)} | {percent(class_scores[0])} | {percent(class_scores[1])} | "
                     f"{row.latency_median_mean_ms:.2f} | {row.latency_p95_mean_ms:.2f} |")
    for model, result in rag_summary.items():
        lines.append(f"| {model} | ۱ | {percent(result['accuracy'])} | {percent(result['macro_f1'])} | "
                     f"{percent(result['class_f1']['HAPPY'])} | {percent(result['class_f1']['SAD'])} | "
                     f"{result['latency_ms_median']:.2f} | {result['latency_ms_p95']:.2f} |")
    lines += ["", "در دو مدل سبک، تأخیرها میانگین آمارهٔ هر seed هستند. سنجش سرعت در جلسات و مسیرهای "
              "متفاوت انجام شده و نباید به‌عنوان مقایسهٔ مستقیم سرعت بین خانواده‌ها تفسیر شود.", "",
              f"تعداد پارامتر MeanPool برابر {int(attention_summary.loc['MeanPool', 'params']):,} و "
              f"SelfAttention برابر {int(attention_summary.loc['SelfAttention', 'params']):,} است. "
              f"زمان ثبت‌شدهٔ ساخت نمایهٔ BM25 برابر {rag_index['bm25_seconds']:.2f} ثانیه و نمایهٔ "
              f"برداری برابر {rag_index['dense_seconds']:.2f} ثانیه است؛ این دو زمان جزو تأخیر هر نظر نیستند. "
              "اجرای اعتبارسنجی RAG در دو نشست انجام شد، بنابراین تأخیر ذخیره‌شدهٔ آن را نباید اندازه‌گیری یک نشست واحد دانست.", "",
              "برای زمینه، Macro-F1 تاریخی مدل‌های BERT و خط پایه در جدول زیر آمده است؛ این مدل‌ها معماری و "
              "پیش‌آموزش متفاوت دارند و این جدول آزمون اثر Attention یا بازیابی نیست.", "",
              "| مدل تاریخی | Macro-F1 ٪ |", "|---|---:|"]
    for _, row in bert_summary.iterrows():
        spread = "" if pd.isna(row.f1_std) else f" ± {percent(row.f1_std)}"
        lines.append(f"| {row.model} | {percent(row.f1_mean)}{spread} |")
    lines += ["",
              "## مقایسه‌های زوجی از پیش تعیین‌شده", "",
              "| مقایسه | اختلاف Macro-F1، واحد درصد | بازهٔ اطمینان ۹۵٪ | فقط مبنا درست | فقط روش جدید درست | p خام | p اصلاح‌شدهٔ هولم |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name, result in zip(names, comparisons):
        lines.append(f"| {name} | {percent(result['delta'])} | [{percent(result['ci'][0])}, "
                     f"{percent(result['ci'][1])}] | {result['baseline_only']} | {result['candidate_only']} | "
                     f"{result['p']:.3g} | {result['p_holm']:.3g} |")
    lines += ["", f"بازه‌ها از {BOOTSTRAPS} بازنمونه‌گیری زوجی با seed برابر {RANDOM_SEED} محاسبه شدند. "
              "در مقایسهٔ Attention، شناسه‌های یکسان برای هر سه seed بازنمونه‌گیری و اختلاف‌ها میانگین گرفته شدند؛ "
              "این بازه عدم‌قطعیت نمونه‌های آزمون را می‌سنجد و تغییرپذیری ناشی از seed را به‌تنهایی برآورد نمی‌کند. "
              "مک‌نمار برای seed ۴۲ یا اجرای قطعی، اختلاف درستی پیش‌بینی را می‌سنجد، نه اختلاف مستقیم Macro-F1. "
              "اصلاح هولم بر چهار مقایسهٔ این جدول اعمال شده است. اعداد p بسیار کوچک ممکن است به علت دقت محاسباتی صفر نمایش داده شوند.", "",
              "## تحلیل خطا", "",
              "| روش RAG | مثبتِ اشتباه به منفی | منفیِ اشتباه به مثبت | خروجی نامعتبر |",
              "|---|---:|---:|---:|"]
    for model, result in rag_summary.items():
        matrix = result["confusion_matrix"]
        lines.append(f"| {model} | {matrix[0][1]} | {matrix[1][0]} | {matrix[0][2] + matrix[1][2]} |")
    lines += ["", "خروجی نامعتبر حذف نشده و به‌عنوان پیش‌بینی نادرست در دقت و Macro-F1 محاسبه شده است. "
              "ماتریس‌ها نشان می‌دهند خطاهای کلاس مثبت در این اجراها بیشتر از خطاهای کلاس منفی است. "
              "دسته‌بندی کیفی پیشین فقط به خطاهای مدل‌های BERT و نمونه‌های seed ۴۲ مربوط است؛ "
              "جزئیات آن در docs/error-analysis.md آمده است.", "",
              "## محدودیت‌ها", "",
              "- مجموعهٔ آزمون پیش‌تر دیده شده است؛ نتایج تأییدی مستقل نیازمند آزمون تازه‌اند.",
              "- شناسه‌های نمونه‌های بازیابی‌شده ذخیره شده‌اند، ولی عضویت مستقل آن‌ها در train از فایل‌های خروجی به‌تنهایی تأیید نشده است.",
              "- مدل‌های BERT پیش‌آموزش‌دیده، طبقه‌بندهای سبک آموزش‌دیده از ابتدا و مدل مولد یکسان نیستند؛ "
              "نتایج آن‌ها اثر جداگانهٔ معماری را نشان نمی‌دهد.",
              "- بازه‌ها عدم‌قطعیت نمونه‌گیری آزمون را نشان می‌دهند و عدم‌قطعیت انتخاب داده یا تنظیمات را پوشش نمی‌دهند.",
              "- زمان ساخت نمایه جداگانه در outputs/full/rag/test/rag_index.json ثبت شده است.", ""]
    output = ROOT / "docs" / "full-results-analysis.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Analysis written: {output}")


if __name__ == "__main__":
    main()
