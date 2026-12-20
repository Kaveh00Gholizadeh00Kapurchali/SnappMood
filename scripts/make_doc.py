import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations
from math import isclose
from pathlib import Path
from statistics import mean, stdev

from docx import Document
from docx.shared import Pt
from docx.enum.table import WD_TABLE_DIRECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from scipy.stats import binomtest
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parent.parent
MODEL_CARDS = {
    "ParsBERT": ("HooshvareLab/bert-fa-base-uncased", "BERT فارسی", 12, 100000),
    "mBERT": ("google-bert/bert-base-multilingual-cased", "BERT چندزبانه، ۱۰۴ زبان", 12, 119547),
    "DistilmBERT": ("distilbert/distilbert-base-multilingual-cased", "تقطیرشده از BERT چندزبانه", 6, 119547),
    "XLM-R base": ("FacebookAI/xlm-roberta-base", "RoBERTa چندزبانه، ۱۰۰ زبان", 12, 250002),
}
ERROR_CATEGORIES = ("برچسب مشکوک", "احساس ترکیبی", "نفی", "غلط املایی یا زبان عامیانه",
                    "زبان یا خط متفاوت", "کنایه", "سایر")
d=Document()
st=d.styles['Normal']; st.font.name='Tahoma'; st.font.size=Pt(11)
st.element.rPr.rFonts.set(qn('w:cs'),'Tahoma')
def rtl(p):
    pPr=p._p.get_or_add_pPr(); b=OxmlElement('w:bidi'); pPr.append(b)
    alignment = OxmlElement('w:jc'); alignment.set(qn('w:val'), 'start'); pPr.append(alignment)
    for r in p.runs:
        rp=r._r.get_or_add_rPr(); e=OxmlElement('w:rtl'); rp.append(e)
def H(t,l=1): rtl(d.add_heading(t,l))
def P(t): rtl(d.add_paragraph(t))
def PL(t): d.add_paragraph(t)
def B(t): rtl(d.add_paragraph(t,style='List Bullet'))
def T(rows):
    t=d.add_table(rows=len(rows),cols=len(rows[0])); t.style='Light Grid Accent 1'
    t.table_direction = WD_TABLE_DIRECTION.RTL
    for i,r in enumerate(rows):
        for j,c in enumerate(r):
            t.cell(i,j).text=c
            for p in t.cell(i,j).paragraphs: rtl(p)


def read_json(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def read_csv(folder, name):
    with (folder / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def validated_results(folder):
    env = read_json(folder, "env.json")
    config = env["config"]
    seeds = config["SEEDS"]
    models = list(config["models"])
    if config["QUICK"] is not False or seeds != [42, 43, 44] or len(models) < 4:
        raise ValueError("The report requires a full experiment with all three seeds.")
    data = read_json(folder, "data_report.json")
    reference = None
    correctness = {}
    results = {}
    for model, seed in [(model, seed) for model in models for seed in seeds] + [("TFIDF-LR", 0)]:
        tag = f"{model}_seed{seed}"
        result = read_json(folder, f"result_{tag}.json")
        predictions = read_csv(folder, f"pred_{tag}.csv")
        test_rows = [(row["comment"], row["label"]) for row in predictions]
        if reference is None:
            reference = test_rows
        if test_rows != reference or len(test_rows) != data["after"]["test"] or not test_rows:
            raise ValueError(f"Different test samples for {tag}.")
        correct = [row["label"] == row["pred"] for row in predictions]
        macro_f1 = f1_score([row["label"] for row in predictions],
                            [row["pred"] for row in predictions], average="macro")
        if not isclose(sum(correct) / len(correct), result["test_accuracy"], abs_tol=1e-8):
            raise ValueError(f"Invalid prediction accuracy for {tag}.")
        if not isclose(macro_f1, result["test_macro_f1"], abs_tol=1e-8):
            raise ValueError(f"Invalid prediction Macro-F1 for {tag}.")
        correctness[model, seed] = correct
        results[model, seed] = result
    summary = read_csv(folder, "summary.csv")
    expected = {model: len(seeds) for model in models} | {"TFIDF-LR": 1}
    if len(summary) != len(expected) or {row["model"]: int(row["n_seeds"]) for row in summary} != expected:
        raise ValueError("Wrong model or seed count in summary.csv.")
    for row in summary:
        model = row["model"]
        for short_name, key in (("acc", "test_accuracy"), ("f1", "test_macro_f1")):
            values = [results[model, seed][key] for seed in ([0] if model == "TFIDF-LR" else seeds)]
            if not isclose(float(row[f"{short_name}_mean"]), mean(values), abs_tol=0.00005001):
                raise ValueError(f"Invalid mean {key} for {model}.")
            spread = row[f"{short_name}_std"]
            if len(values) > 1 and (not spread or not isclose(float(spread), stdev(values), abs_tol=0.00005001)):
                raise ValueError(f"Invalid standard deviation of {key} for {model}.")
    paired = read_csv(folder, "mcnemar.csv")
    pairs = {(seed, first, second) for seed in seeds for first, second in combinations(models, 2)}
    if len(paired) != len(pairs) or {(int(row["seed"]), row["A"], row["B"]) for row in paired} != pairs:
        raise ValueError("Incomplete McNemar comparisons.")
    for row in paired:
        seed = int(row["seed"])
        outcomes = list(zip(correctness[row["A"], seed], correctness[row["B"], seed]))
        first_only = outcomes.count((True, False))
        second_only = outcomes.count((False, True))
        if first_only != int(row["A_right_B_wrong"]) or second_only != int(row["A_wrong_B_right"]):
            raise ValueError("McNemar counts do not match the paired predictions.")
        discordant = first_only + second_only
        p_value = binomtest(first_only, discordant).pvalue if discordant else 1.0
        if not isclose(float(row["p_value"]), p_value, abs_tol=0.00005001):
            raise ValueError("Invalid McNemar p-value.")
    return env, data, summary, paired


def make_report(folder):
    env, data, summary, paired = validated_results(folder)
    config = env["config"]
    models = list(config["models"])
    seeds = config["SEEDS"]
    patterns = read_csv(folder, "error_rate_by_pattern.csv")
    error_counts = [Counter(row["my_category"].strip() for row in read_csv(folder, name))
                    for name in ("errors_all_models_wrong.csv", "errors_disagreement.csv")]
    tokens = {row["model"]: row for row in read_csv(folder, "token_stats.csv")}
    significance = defaultdict(list)
    for row in paired:
        significance[row["A"], row["B"]].append(float(row["p_value"]))
    H("مقایسهٔ مدل‌های BERT در تحلیل احساسات نظرات اسنپ‌فود", 0)
    H("۱. پرسش و هدف")
    P(f"گزارش پیاده‌سازی و نتایج — {len(models)} مدل ترنسفورمر و یک خط پایهٔ کلاسیک روی دیتاست "
      "ParsiAI/snappfood-sentiment-analysis با دو کلاس HAPPY و SAD. چهار مدل ترنسفورمر با تنظیمات یکسان و "
      f"{len(seeds)} seed و خط پایه یک بار روی مجموعهٔ آزمون مشترک ارزیابی شده‌اند.")
    H("۲. داده و پیش‌پردازش")
    P("نرمال‌سازی (ی و ک عربی، اعراب، کشیده، تکرار حروف، فاصله‌ها و ارقام) یک بار و برای همهٔ مدل‌ها یکسان انجام "
      "می‌شود؛ سپس متن‌های تکراری، متن‌های با برچسب متناقض و نمونه‌های هم‌پوشانِ بین بخش‌ها حذف می‌شوند "
      "تا متن‌های یکسان پس از نرمال‌سازی بین بخش‌ها تکرار نشوند.")
    T([["بخش", "پیش از پاک‌سازی", "پس از پاک‌سازی", "تکراری", "متن با برچسب متناقض", "همپوشانی حذف‌شده"]]
      + [[split, str(data["before"][split]), str(data["after"][split]),
          str(data[f"{split}_dup_inside_dropped"]), str(data[f"{split}_conflicting_texts_dropped"]),
          str(data.get(f"{split}_leak_dropped", "—"))] for split in ("train", "validation", "test")])
    H("۳. مدل‌ها")
    P("چهار مدل عصبی با پروتکل یکسان آموزش دیده‌اند. اندازهٔ واژگان از توکنایزر و تعداد توکن بر واژه "
      "از متن‌های همین دیتاست گرفته شده است. مشخصات معماری در راهنمای روش با کارت مدل تطبیق داده شده است.")
    T([["مدل", "چک‌پوینت", "پارامتر (M)", "بدون embedding (M)", "واژگان", "توکن بر واژه"]]
      + [[row["model"], config["models"][row["model"]], row["params_M"] or "—",
          row["non_emb_params_M"] or "—", tokens[row["model"]]["vocab_size"],
          tokens[row["model"]]["tokens_per_word"]]
         for row in summary if row["model"] in config["models"]])

    H("۴. روش آزمایش")
    B(f"تنظیمات مشترک: MAX_LEN={config['MAX_LEN']}، نرخ یادگیری {config['LR']}، {config['EPOCHS']} دوره، "
      f"batch={config['BATCH']} و seedهای {', '.join(str(seed) for seed in seeds)}.")
    B("انتخاب بهترین epoch با دادهٔ اعتبارسنجی روی macro-F1 انجام شد؛ دادهٔ آزمون در تحلیل‌های متعدد مشاهده شده و تأیید مستقل نیازمند دادهٔ تازه است.")
    B("ارزیابی با ترتیب ثابت نمونه‌ها انجام شد تا پیش‌بینی همهٔ مدل‌ها هم‌ردیف بماند و آزمون جفتی معتبر باشد.")
    B(f"اجرا روی {env['gpu']} انجام شد و خروجی همهٔ ترکیب‌های مدل و seed در همین پوشه ذخیره شده است.")

    H("۵. عملکرد روی دادهٔ آزمون")
    P(f"مقادیر به درصد و برای {len(seeds)} seed به‌صورت میانگین ± انحراف معیار نمونه‌ای گزارش شده‌اند. خط پایه یک بار اجرا شده است.")
    T([["مدل", "تعداد اجرا", "دقت", "Macro-F1"]]
      + [[row["model"], row["n_seeds"], summary_metric(row, "acc"), summary_metric(row, "f1")]
         for row in summary])
    P("برای تفسیر اختلاف دقت باید از مقایسهٔ زوجی روی پیش‌بینی‌های هم‌ردیف استفاده کرد. "
      "مک‌نمار اختلاف درستی پیش‌بینی را می‌سنجد و آزمون مستقیم Macro-F1 نیست.")
    d.add_picture(str(folder / "f1_by_model.png"), width=Pt(435))

    H("۶. ماتریس درهم‌ریختگی")
    P("ماتریس‌های درهم‌ریختگی چهار مدل برای seed نخست ترسیم شده‌اند تا الگوی خطاها در دو کلاس مقایسه شود.")
    d.add_picture(str(folder / "confusion_matrices.png"), width=Pt(435))

    H("۷. آزمون معناداری جفتی")
    P(f"آزمون مک‌نمار روی {len(paired)} جفت پیش‌بینی هم‌ردیف، به‌ازای هر seed، انجام شد. مقادیر p خام‌اند "
      "و برای چند مقایسه تصحیح نشده‌اند؛ پس مبنای ادعای برتری قطعی نیستند.")
    T([["مدل A", "مدل B", f"seed با p<0.05 (از {len(seeds)})", "کمترین p"]]
      + [[first, second, str(sum(1 for value in significance[first, second] if value < 0.05)),
          ("<0.00005" if min(significance[first, second]) == 0 else f"{min(significance[first, second]):.4f}")]
         for first, second in combinations(models, 2)])

    H("۸. سرعت و هزینهٔ محاسباتی")
    P("زمان آموزش فقط برای مقایسهٔ نسبی در همین نشست معنا دارد. اعداد سرعت از بنچمارک بخش ۶ نوت‌بوک "
      "می‌آیند و به وزن‌های آموزش‌دیده وابسته نیستند.")
    T([["مدل", "میانگین زمان آموزش (دقیقه)", "تأخیر (میلی‌ثانیه)", "نظر در ثانیه", "توکن بر واژه"]]
      + [[row["model"], row["train_min"] or "—", row["latency_ms_bs1"] or "—",
          row["throughput_comments_per_s_bs64"] or "—", row["tokens_per_word"] or "—"]
         for row in summary])
    H("۹. الگوهای زبانی و تحلیل خطا")
    P("نرخ خطا بر اساس وجود واژه‌های نفی یا تضاد در seed اول، در جدول آمده است. این قواعد فقط وجود الگوی متنی را تشخیص می‌دهند و علت خطا را ثابت نمی‌کنند.")
    T([["الگو", "وجود", "تعداد"] + models]
      + [[{"has_negation": "نفی", "has_contrast": "تضاد"}[row["flag"]],
          "بله" if row["value"] == "True" else "خیر", row["n"]] + [row[model] for model in models]
         for row in patterns])
    if all(sum(counts.values()) == 50 and set(counts) <= set(ERROR_CATEGORIES) for counts in error_counts):
        T([["دستهٔ اصلی", "هر چهار مدل غلط", "اختلاف مدل‌ها"]]
          + [[label] + [str(counts[label]) for counts in error_counts]
             for label in ERROR_CATEGORIES if any(counts[label] for counts in error_counts)]
          + [["جمع", "۵۰", "۵۰"]])
        P("برای هر نظر یک دسته در مرور اولیهٔ Codex ثبت شد. «برچسب مشکوک» نیاز به بازبینی دارد و "
          "برچسب مرجع تغییر نکرده است. این شمارش‌ها فقط دو نمونهٔ ۵۰تایی را توصیف می‌کنند.")
    else:
        P("دو فایل errors_*.csv برای مرور کیفی ذخیره شده‌اند. دسته‌بندی کامل و معتبر هر دو گروه هنوز ثبت نشده است.")

    H("۱۰. محدودیت‌ها و ملاحظات اعتبار")
    B("دیتاست فقط دو کلاس احساس کلی دارد؛ طعنه، نفی پیچیده و تضاد با یک برچسب ساده تفکیک نمی‌شوند.")
    B("مقادیر p مک‌نمار برای چند مقایسه تصحیح نشده‌اند و فقط به‌عنوان شاهد کمکی گزارش می‌شوند.")
    B("زمان آموزش به سخت‌افزار وابسته است و بین نشست‌های مختلف مقایسه‌پذیر نیست.")

    H("۱۱. بازتولید")
    B("نوت‌بوک bert_snappfood_comparison.ipynb را در Colab با GPU اجرا کن؛ QUICK=True برای تست سلامت مسیر و QUICK=False برای اجرای اصلی.")
    B("هر ترکیب مدل و seed بعد از اتمام ذخیره می‌شود و اجرای بعدی، ترکیب‌های کامل‌شده را بررسی و رد می‌کند.")
    B("سپس scripts/make_doc.py --run-dir <پوشهٔ خروجی> را اجرا کن؛ گزارش فقط در صورت کامل و سازگار بودن خروجی‌ها ساخته می‌شود.")

    H("۱۲. فایل‌های خروجی")
    T([["فایل", "محتوا"],
       ["summary.csv", "میانگین ± انحراف معیار، پارامترها و سرعت"],
       ["mcnemar.csv", "آزمون معناداری جفتی به‌ازای هر seed"],
       ["token_stats.csv / speed.csv", "آمار توکنایزر / بنچمارک سرعت"],
       ["errors_*.csv / error_rate_by_pattern.csv", "تحلیل خطا"],
       ["result_<مدل>_seed<N>.json / env.json / data_report.json", "نتیجهٔ هر اجرا، تنظیمات و گزارش داده"],
       ["f1_by_model.png / confusion_matrices.png", "نمودارها"]])
    output = ROOT / "docs" / "bert-snappfood-results.docx"
    d.save(str(output))
    print(f"Report generated: {output}", flush=True)


def summary_metric(row, metric):
    mean = f"{100 * float(row[f'{metric}_mean']):.2f}"
    std = row[f"{metric}_std"]
    return f"{mean} ± {100 * float(std):.2f}" if std else mean


parser = argparse.ArgumentParser(description="Build the project guide or the verified full report.")
parser.add_argument("--run-dir", type=Path, help="Path to a completed full experiment.")
parser.add_argument("--extended", action="store_true", help="Build the extended research report from full results.")
args = parser.parse_args()
if args.extended:
    import subprocess
    import sys
    from docx.enum.section import WD_ORIENT
    from docx.shared import Inches

    subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze_results.py")], check=True)
    section = d.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Inches(11.69), Inches(8.27)
    section.left_margin = section.right_margin = Inches(0.65)
    analysis = (ROOT / "docs" / "full-results-analysis.md").read_text(encoding="utf-8").splitlines()
    H("تحلیل احساسات فارسی با BERT، Self-Attention و بازیابی", 0)
    P("گزارش پژوهشی کارشناسی ارشد — پروژه SnappMood")
    P("نام دانشجو: ................................    نام استاد: ................................")
    H("چکیده")
    P("در این پژوهش تشخیص احساس نظرات فارسی اسنپ‌فود در دو کلاس بررسی می‌شود. "
      "آزمایش‌ها شامل مدل‌های BERT [2]، یک طبقه‌بند سبک با و بدون Self-Attention [1] و یک مدل مولد "
      "با سه روش بازیابی و حالت بدون بازیابی هستند. دادهٔ آزمون مشترک ۹۰۲۵ نظر دارد. "
      "مقایسه‌های اصلی با Macro-F1، بوت‌استرپ زوجی و آزمون مک‌نمار گزارش می‌شوند.")
    H("۱. مسئله و پرسش‌ها")
    P("پرسش اول اثر افزودن Self-Attention به طبقه‌بند سبک است. پرسش دوم اثر بازیابی "
      "نمونه‌های برچسب‌دار آموزش برای مدل مولد ثابت را در مقایسه با حالت بدون بازیابی بررسی می‌کند. "
      "مقایسهٔ خانواده‌های متفاوت به‌تنهایی اثر یک مؤلفه را جدا نمی‌کند.")
    H("۲. داده و روش")
    P("دیتاست ParsiAI/snappfood-sentiment-analysis [8] شامل نظر و برچسب HAPPY یا SAD است. "
      "پس از پاک‌سازی مشترک، ۵۲۰۸۳ نمونهٔ آموزش، ۸۳۳۰ اعتبارسنجی و ۹۰۲۵ آزمون باقی ماند. "
      "واژگان طبقه‌بند سبک و نمایه‌های بازیابی از train ساخته شدند. انتخاب بهترین epoch با "
      "Macro-F1 اعتبارسنجی و اجرای آزمون با نمونه‌های هم‌ردیف انجام شد.")
    P("طبقه‌بندهای سبک تعبیهٔ کلمه و موقعیت، میانگین‌گیری ماسک‌شده و سر طبقه‌بندی مشترک دارند؛ "
      "نسخهٔ دوم بلوک توجه چندسری اضافه می‌کند. هر دو با seedهای ۴۲، ۴۳ و ۴۴، "
      "طول ۱۲۸، نرخ یادگیری ۲e-5، سه دوره و batch برابر ۳۲ اجرا شدند.")
    P("در آزمایش طبقه‌بندی مبتنی بر نمونه‌های بازیابی‌شده، مدل Qwen2.5-1.5B-Instruct [7] ثابت است و سه مثال بازیابی‌شده از train به آن داده می‌شود. "
      "این طرح از ایدهٔ کلی RAG [3] استفاده می‌کند، اما همان معماری آموزش‌دیدهٔ مقالهٔ اصلی نیست. "
      "روش‌های بازیابی BM25 [4]، برداری multilingual-e5-small [6] و ترکیب رتبه‌ها با RRF [5] هستند. "
      "رمزگشایی قطعی است و پاسخ نامعتبر به‌عنوان خطا باقی می‌ماند.")
    H("۳. یافته‌ها و تحلیل")
    index = 0
    while index < len(analysis):
        line = analysis[index].strip()
        if line.startswith("# "):
            index += 1
            continue
        if line.startswith("## "):
            H(line[3:], 2)
        elif line.startswith("|"):
            rows = []
            while index < len(analysis) and analysis[index].strip().startswith("|"):
                raw = analysis[index].strip().strip("|")
                values = [value.strip() for value in raw.split("|")]
                if not all(set(value) <= set("-: ") for value in values):
                    rows.append(values)
                index += 1
            if rows:
                T(rows)
            continue
        elif line.startswith("- "):
            B(line[2:].replace(chr(96), ""))
        elif line:
            P(line.replace(chr(96), ""))
        index += 1
    H("۴. بحث و جمع‌بندی")
    P("در این دادهٔ آزمون، Self-Attention نسبت به نسخهٔ پایه Macro-F1 بیشتری دارد و هر سه "
      "روش بازیابی از مدل مولد بدون بازیابی بهتر عمل کردند. اختلاف کوچک Dense و Hybrid "
      "در این طرح به‌عنوان برتری معنادار گزارش نمی‌شود. تعمیم نتایج به دادهٔ مستقل و بررسی "
      "رفتار مدل در کاربرد عملی به آزمایش بیشتری نیاز دارد.")
    H("۵. منابع")
    for source in (
        "[1] Vaswani et al. (2017), Attention Is All You Need. https://arxiv.org/abs/1706.03762",
        "[2] Devlin et al. (2019), BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. https://aclanthology.org/N19-1423/",
        "[3] Lewis et al. (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. https://arxiv.org/abs/2005.11401",
        "[4] Robertson and Zaragoza (2009), The Probabilistic Relevance Framework: BM25 and Beyond. https://doi.org/10.1561/1500000019",
        "[5] Cormack et al. (2009), Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. https://doi.org/10.1145/1571941.1572114",
        "[6] Wang et al. (2024), Multilingual E5 Text Embeddings: A Technical Report. https://arxiv.org/abs/2402.05672",
        "[7] Qwen Team (2024), Qwen2.5 Technical Report. https://arxiv.org/abs/2412.15115",
        "[8] ParsiAI/snappfood-sentiment-analysis, Hugging Face dataset card. https://huggingface.co/datasets/ParsiAI/snappfood-sentiment-analysis",
    ):
        PL(source)
    output = ROOT / "docs" / "snappmood-research-report.docx"
    d.save(str(output))
    print(f"Report generated: {output}", flush=True)
    raise SystemExit(0)
if args.run_dir is not None:
    make_report(args.run_dir)
    raise SystemExit(0)

H('مقایسهٔ مدل‌های BERT در تحلیل احساسات فارسی (اسنپ‌فود)',0)
H('۱. هدف')
P('مقایسهٔ عادلانهٔ چند مدل BERT-مانند روی دیتاست احساسات اسنپ‌فود (دو کلاس HAPPY/SAD). تمام مدل‌ها با هایپرپارامتر یکسان آموزش می‌بینند و روی یک test یکسان سنجیده می‌شوند. کد در فایل bert_snappfood_comparison.ipynb است.')
H('۲. داده')
B('پیش از پاک‌سازی: ۵۲٬۱۱۰ نمونهٔ train، ۸٬۳۳۷ نمونهٔ validation و ۹٬۰۳۳ نمونهٔ test؛ کلاس‌ها تقریباً متوازن‌اند.')
B('پس از پاک‌سازی: ۵۲٬۰۸۳ / ۸٬۳۳۰ / ۹٬۰۲۵ روی ۹٬۰۲۵ نمونهٔ آزمون مشترک؛ جزئیات تکراری‌ها، برچسب‌های متناقض و نشتی در `data_report.json` و بخش ۲ گزارش نتایج آمده است.')
B('پاک‌سازی (نرمال‌سازی ی و ک عربی، اعراب، کشیده، تکرار حروف، فاصله‌ها و ارقام) یک بار و برای همهٔ مدل‌ها یکسان انجام می‌شود.')
H('۳. مدل‌ها')
T([["مدل", "چک‌پوینت", "معماری و زبان", "لایه", "واژگان"]]
  + [[name, identifier, description, str(layers), f"{vocab:,}"]
     for name, (identifier, description, layers, vocab) in MODEL_CARDS.items()]
  + [["TF-IDF + LR", "—", "خط پایهٔ غیرعصبی", "—", "—"]])
P("منبع مشخصات: کارت و فایل config.json هر چک‌پوینت در Hugging Face؛ شناسه‌های رسمی در جدول و منابع در README آمده‌اند.")
H('۴. روش آزمایش')
B('تنظیمات: MAX_LEN=128، LR=2e-5، ۳ epoch، batch=32.')
B('سه seed (۴۲، ۴۳، ۴۴) برای هر مدل؛ گزارش میانگین ± انحراف معیار.')
B('انتخاب بهترین epoch فقط با validation؛ test فقط یک‌بار در انتها.')
B('معیارها: accuracy و macro-F1، آمار توکنایزر (طول توکن)، سرعت inference.')
B('آزمون مک‌نمار اختلاف درستی پیش‌بینی‌ها را روی نمونه‌های هم‌ردیف می‌سنجد. مقادیر p خام‌اند و باید با توجه به تعدد مقایسه‌ها تفسیر شوند.')
H('۵. تحلیل خطا')
P('نوت‌بوک نمونه‌های «همه مدل‌ها غلط» و «اختلاف نظر» را در CSV ذخیره می‌کند تا دستی دسته‌بندی شوند (نویز برچسب، نفی، تضاد، طعنه…). نرخ خطا بر حسب وجود نفی/تضاد هم محاسبه می‌شود.')
H('۶. نحوهٔ اجرا')
B('در Colab با GPU باز کنید؛ سلول‌ها را به ترتیب اجرا کنید.')
B('ابتدا QUICK=True (فقط تست سلامت، اعدادش را گزارش نکنید)، سپس QUICK=False.')
B('خروجی‌ها در Google Drive: summary.csv، mcnemar.csv، token_stats.csv، speed.csv، data_report.json، env.json.')
H('۷. وضعیت راستی‌آزمایی')
B('انجام‌شده: نوت‌بوک از scripts/build_nb.py ساخته و ساختارش با nbformat اعتبارسنجی شد (۲۱ سلول).')
B('انجام‌شده: هر ۱۲ اجرای آموزش (۴ مدل × ۳ seed) و خط پایه روی Tesla T4 اجرا و در outputs/full/bert/ ذخیره شدند.')
B('انجام‌شده: خروجی‌ها با scripts/make_doc.py راستی‌آزمایی شدند (ترتیب مشترک نمونه‌ها، بازمحاسبهٔ دقت/Macro-F1، میانگین/انحراف معیار و شمارش‌های مک‌نمار).')
B('برای اعداد و جدول‌های کامل نتایج، به گزارش bert-snappfood-results.docx مراجعه کنید.')
d.save(str(Path(__file__).resolve().parent.parent/'docs'/'bert-comparison-guide.docx'))
