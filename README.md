# مقایسهٔ مدل‌های BERT در تحلیل احساسات فارسی (اسنپ‌فود)

مقایسهٔ عادلانهٔ ParsBERT، mBERT، DistilmBERT و XLM-R در برابر خط پایهٔ TF-IDF + LR روی دیتاست
`ParsiAI/snappfood-sentiment-analysis` (دو کلاس HAPPY/SAD). چهار مدل ترنسفورمر با هایپرپارامتر یکسان و سه seed و خط پایهٔ کلاسیک یک بار اجرا شده‌اند.

وضعیت: هر ۱۲ اجرای آموزش (۴ مدل × ۳ seed) روی Tesla T4 کامل شده و نتایج `outputs/full/bert/` با
`scripts/make_doc.py` راستی‌آزمایی می‌شوند (ترتیب نمونه‌ها، بازمحاسبهٔ دقت/Macro-F1، میانگین‌ها و شمارش‌های مک‌نمار).

## نتایج

روی ۹٬۰۲۵ نمونهٔ آزمون مشترک؛ میانگین ± انحراف معیار نمونه‌ای روی سه seed. خط پایه یک‌بار اجرا شده است.

| مدل | دقت | Macro-F1 | پارامتر (M) | آموزش (دقیقه) | تأخیر bs=1 (ms) | توان عملیاتی bs=64 (نظر/ثانیه) |
|---|---|---|---:|---:|---:|---:|
| XLM-R | ۸۷٫۸۰ ± ۰٫۰۵ | ۸۷٫۷۸ ± ۰٫۰۵ | ۲۷۸٫۰ | ۱۳٫۶ | ۹٫۵۶ | ۷۵۸ |
| ParsBERT | ۸۷٫۲۳ ± ۰٫۲۳ | ۸۷٫۲۱ ± ۰٫۲۲ | ۱۶۲٫۸ | ۹٫۹ | ۸٫۵۹ | ۸۱۶ |
| mBERT | ۸۷٫۰۹ ± ۰٫۱۱ | ۸۷٫۰۷ ± ۰٫۱۰ | ۱۷۷٫۹ | ۱۱٫۲ | ۸٫۸۸ | ۶۳۷ |
| DistilmBERT | ۸۶٫۸۷ ± ۰٫۱۷ | ۸۶٫۸۵ ± ۰٫۱۶ | ۱۳۵٫۳ | ۸٫۱ | ۴٫۵۱ | ۱٬۲۴۵ |
| TF-IDF + LR | ۸۶٫۰۸ | ۸۶٫۰۵ | — | — | — | — |

اختلاف دقت را با پیش‌بینی‌های هم‌ردیف تفسیر کنید؛ مک‌نمار مستقیماً اختلاف Macro-F1 را نمی‌سنجد.

**آزمون مک‌نمار (۱۸ مقایسه، `mcnemar.csv`):** در مقایسه‌های خام، XLM-R در بیشتر seedها نسبت به DistilmBERT و mBERT مقدار p کمتر از ۰٫۰۵ دارد
(مثلاً DistilmBERT ↔ XLM-R: ‏p < 0.001 و 0.0078)؛ ولی اختلاف ParsBERT ↔ mBERT در هیچ seedی معنادار نیست
(‏p = 0.21 / 0.26 / 0.52) و نباید به‌عنوان برتری گزارش شود. مقادیر p برای چند مقایسه تصحیح نشده‌اند.

## داده و پیش‌پردازش

| بخش | پیش از پاک‌سازی | پس از پاک‌سازی | تکراری حذف‌شده | برچسب متناقض | هم‌پوشانی بین‌بخشی |
|---|---:|---:|---:|---:|---:|
| train | ۵۲٬۱۱۰ | ۵۲٬۰۸۳ | ۲۳ | ۲ | — |
| validation | ۸٬۳۳۷ | ۸٬۳۳۰ | ۰ | ۰ | ۷ |
| test | ۹٬۰۳۳ | ۹٬۰۲۵ | ۱ | ۰ | ۷ |

نرمال‌سازی (ی و ک عربی، اعراب، کشیده، تکرار حروف، فاصله‌ها و ارقام) یک بار و برای همهٔ مدل‌ها یکسان انجام می‌شود؛
متن‌های یکسان پس از نرمال‌سازی بین بخش‌ها کنار گذاشته می‌شوند.

## مدل‌ها

| کلید | چک‌پوینت | واژگان | توکن بر واژه | قطع‌شده در ۱۲۸ |
|---|---|---:|---:|---:|
| ParsBERT | `HooshvareLab/bert-fa-base-uncased` | ۱۰۰٬۰۰۰ | ۱٫۲۳ | ۰٫۲۱٪ |
| mBERT | `google-bert/bert-base-multilingual-cased` | ۱۱۹٬۵۴۷ | ۱٫۹۷ | ۱٫۶۲٪ |
| DistilmBERT | `distilbert/distilbert-base-multilingual-cased` | ۱۱۹٬۵۴۷ | ۱٫۹۷ | ۱٫۶۲٪ |
| XLM-R | `FacebookAI/xlm-roberta-base` | ۲۵۰٬۰۰۲ | ۱٫۵۰ | ۰٫۴۹٪ |

منابع: کارت‌های رسمی [ParsBERT](https://huggingface.co/HooshvareLab/bert-fa-base-uncased)،
[mBERT](https://huggingface.co/google-bert/bert-base-multilingual-cased)،
[DistilmBERT](https://huggingface.co/distilbert/distilbert-base-multilingual-cased) و
[XLM-R](https://huggingface.co/FacebookAI/xlm-roberta-base)، به‌همراه `config.json` هر چک‌پوینت.

## روش آزمایش

- تنظیمات مشترک چهار مدل ترنسفورمر: `MAX_LEN=128`، `LR=2e-5`، ۳ epoch، `batch=32`، `SEEDS=[42, 43, 44]`؛ این تنظیمات به خط پایهٔ کلاسیک تعمیم داده نمی‌شوند.
- انتخاب بهترین epoch با `validation` روی `macro_f1`؛ مجموعهٔ آزمون در تحلیل‌های متعدد مشاهده شده و برای تأیید مستقل به دادهٔ تازه نیاز است.
- ارزیابی با ترتیب ثابت (`SequentialSampler`) تا پیش‌بینی‌های همهٔ مدل‌ها هم‌ردیف و آزمون جفتی معتبر بماند.
- معیارها: accuracy، macro-F1، تعداد پارامتر (کل و بدون embedding)، آمار توکنایزر، تأخیر و توان عملیاتی.

## تحلیل خطا

در نظرهای دارای نشانگر نفی یا تضاد، نرخ خطای مشاهده‌شده بیشتر بود (seed نخست، `error_rate_by_pattern.csv`):

| الگو | تعداد | ParsBERT | mBERT | DistilmBERT | XLM-R |
|---|---:|---:|---:|---:|---:|
| بدون نفی | ۶٬۷۹۰ | ۱۱٫۵ | ۱۱٫۷ | ۱۱٫۹ | ۱۱٫۱ |
| با نفی | ۲٬۲۳۵ | ۱۵٫۹ | ۱۶٫۴ | ۱۶٫۹ | ۱۵٫۵ |
| بدون تضاد | ۶٬۱۳۰ | ۱۰٫۹ | ۱۱٫۰ | ۱۱٫۴ | ۱۰٫۶ |
| با تضاد | ۲٬۸۹۵ | ۱۶٫۱ | ۱۶٫۹ | ۱۶٫۸ | ۱۵٫۵ |

دو فایل `errors_all_models_wrong.csv` (همهٔ مدل‌ها غلط) و `errors_disagreement.csv` (اختلاف نظر)
هر کدام ۵۰ نمونه با دستهٔ ثبت‌شده در `my_category` دارند. شمارش‌ها و نمونه‌ها در [تحلیل کیفی خطا](docs/error-analysis.md) آمده‌اند.
روش ارزیابی مرحلهٔ بعد در [پروتکل ارزیابی](docs/evaluation-protocol.md) ثبت شده است.
تحلیل بازتولیدپذیر نتایج کامل در [تحلیل نتایج](docs/full-results-analysis.md) آمده و با
`python scripts/analyze_results.py` از خروجی‌های کامل بازسازی می‌شود.
گزارش پژوهشی با `python scripts/make_doc.py --extended` و منبع ارائه در
`scripts/make_presentation.js` ساخته می‌شود؛ فایل‌های خروجی در پوشهٔ `docs/` هستند.

آزمایش توسعه: `snappfood_self_attention.ipynb` دو طبقه‌بند سبک با و بدون Self-Attention را
روی همان پاک‌سازی و تقسیم داده مقایسه می‌کند. هر دو نوت‌بوک از `scripts/build_nb.py` ساخته
می‌شوند. در Colab یک GPU انتخاب کنید و ابتدا با `QUICK=True` اجرا کنید؛ اجرای اصلی با
`QUICK=False` خروجی را جداگانه در `MyDrive/snappmood_attention/full` می‌نویسد.

`snappfood_rag.ipynb` با یک مدل مولد ثابت، حالت بدون بازیابی، BM25، بازیابی برداری و
ترکیب رتبه‌ها را مقایسه می‌کند. هر دو نمایه فقط از train ساخته می‌شوند. در Colab با GPU
به‌ترتیب `QUICK=True` روی validation، `QUICK=False` روی validation و پس از تثبیت تنظیمات
`QUICK=False` روی test اجرا کنید. خروجی آزمون در `MyDrive/snappmood_rag/full/test` است.

## ساختار پروژه

```
bert_snappfood_comparison.ipynb   نوت‌بوک اصلی (تولیدشده؛ مستقیم ویرایش نکن)
scripts/build_nb.py               سازندهٔ نوت‌بوک — منبع حقیقت کد
scripts/make_doc.py               سازندهٔ گزارش‌های docx
docs/snappmood-research-report.docx  گزارش پژوهشی نهایی
docs/snappmood-presentation.pptx     اسلایدهای ارائه
outputs/full/bert/                خروجی کامل آزمایش BERT
outputs/full/attention/           خروجی کامل Self-Attention
outputs/full/rag/                 خروجی کامل RAG
outputs/quick/                    تست سلامت مسیر (اعدادش در گزارش نمی‌آید)
ckpt/                             چک‌پوینت‌های آموزش — در git نمی‌رود
PROGRESS.md                       چک‌لیست وضعیت پروژه
AGENTS.md                         قواعد کار برای agent
```

## خروجی‌های `outputs/full/bert/`

| فایل | محتوا |
|---|---|
| `env.json` | نسخهٔ کتابخانه‌ها، GPU و تنظیمات آزمایش |
| `data_report.json` | تکراری‌ها، برچسب متناقض و نشتی داده |
| `result_<مدل>_seed<N>.json` | نتیجهٔ هر مدل و seed (+ `result_TFIDF-LR_seed0.json`) |
| `pred_<مدل>_seed<N>.csv` | پیش‌بینی سطری با ترتیب مشترک (در git نمی‌رود) |
| `summary.csv` | میانگین ± انحراف معیار، پارامترها و سرعت |
| `mcnemar.csv` | آزمون معناداری جفتی به‌ازای هر seed |
| `token_stats.csv` / `speed.csv` | آمار توکنایزر / بنچمارک سرعت |
| `errors_*.csv`, `error_rate_by_pattern.csv` | تحلیل خطا |
| `f1_by_model.png`, `confusion_matrices.png` | نمودارها |

## اجرا در Colab

۱. `bert_snappfood_comparison.ipynb` را در Colab باز کن و از `Runtime → Change runtime type` گزینهٔ `T4 GPU` را انتخاب کن.
۲. سلول نصب و سلول تنظیمات را اجرا کن؛ اجازهٔ اتصال به Google Drive را بده. خروجی‌ها در `MyDrive/bert_snappfood/` نوشته می‌شوند.
۳. برای تست سلامت مسیر `QUICK = True` و برای اجرای اصلی `QUICK = False` بگذار و `Run all` بزن.
۴. هر ترکیب مدل و seed بعد از اتمام روی Drive ذخیره می‌شود؛ اگر نشست قطع شد، با همان GPU و تنظیمات از ابتدا اجرا کن — اجراهای کامل‌شده بررسی و رد می‌شوند.
۵. اگر GPU، تنظیمات یا نسخهٔ کتابخانه‌ها با اجرای قبلی یکی نباشد، نوت‌بوک پیش از آموزش متوقف می‌شود تا نتایج ناسازگار با هم قاطی نشوند.
۶. محتویات `MyDrive/bert_snappfood/full/` را در `outputs/full/bert/` کپی کن.

## ساخت گزارش‌ها

```powershell
.\.venv\Scripts\python.exe scripts/make_doc.py --extended
```

بازسازی تحلیل و گزارش به همهٔ فایل‌های پیش‌بینی `pred_*.csv` در پوشه‌های کامل BERT، Attention و RAG آزمون نیاز دارد. این فایل‌ها طبق قواعد پروژه وارد Git نمی‌شوند؛ بعد از clone باید نسخه‌های اصلی خروجی Colab را در همان مسیرها کپی کرد.
برای بازسازی ارائه به Node.js و بستهٔ `pptxgenjs` نیاز است؛ سپس `node scripts/make_presentation.js` را اجرا کنید. بررسی هندسهٔ تکمیلی، در صورت دسترسی به helper، با تنظیم متغیر `SLIDES_LAYOUT_HELPER` فعال می‌شود.
برای تغییر نوت‌بوک، `scripts/build_nb.py` را ویرایش کن و `python scripts/build_nb.py` را اجرا کن.

## محدودیت‌ها

- دیتاست فقط دو کلاس احساس کلی دارد؛ طعنه، نفی پیچیده و تضاد با یک برچسب ساده تفکیک نمی‌شوند.
- معناداری اختلاف به پیش‌بینی‌های زوجی و روش آزمون بستگی دارد؛ برای اختلاف‌ها آستانهٔ ثابت ۰٫۷ واحد درصد وجود ندارد.
- مقادیر p مک‌نمار خام‌اند و برای چند مقایسه تصحیح نشده‌اند.
- زمان آموزش به GPU وابسته است و فقط برای مقایسهٔ نسبی همان نشست معنا دارد؛ برای سرعت، بخش ۶ نوت‌بوک ملاک است.

## مجوز

کد این پروژه با مجوز [MIT](LICENSE) منتشر شده است. دیتاست و چک‌پوینت‌های مدل‌ها مجوز
مستقل خود را دارند و تابع شرایط کارت رسمی هر کدام روی HuggingFace هستند.
