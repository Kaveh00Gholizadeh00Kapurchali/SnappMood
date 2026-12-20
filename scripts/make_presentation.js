const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const layout = process.env.SLIDES_LAYOUT_HELPER ? require(process.env.SLIDES_LAYOUT_HELPER) : null;

const root = path.resolve(__dirname, "..");
const rag = JSON.parse(fs.readFileSync(path.join(root, "outputs/full/rag/test/rag_summary.json"), "utf8"));
const attentionLines = fs.readFileSync(path.join(root, "outputs/full/attention/attention_summary.csv"), "utf8").trim().split(/\r?\n/);
const attentionColumns = attentionLines[0].split(",");
const attention = Object.fromEntries(attentionLines.slice(1).map(line => {
  const fields = line.split(",");
  return [fields[0], Object.fromEntries(attentionColumns.map((column, index) => [column, fields[index]]))];
}));
const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.rtlMode = true;
pptx.author = "SnappMood";
pptx.subject = "Persian sentiment classification research";
pptx.title = "SnappMood - BERT, Self-Attention and RAG";
pptx.lang = "fa-IR";
pptx.theme = { headFontFace: "Tahoma", bodyFontFace: "Tahoma", lang: "fa-IR" };
const COLORS = { background: "F6F8FC", ink: "12243A", muted: "526479", accent: "087E8B", orange: "E89536", white: "FFFFFF" };
const slideList = [];

function text(slide, content, x, y, w, h, options = {}) {
  const terms = { "Self-Attention": "خودتوجهی", "Macro-F1": "اف۱ ماکرو", "Qwen2.5": "کیوون ۲٫۵",
    "BM25": "بی‌ام‌۲۵", "E5": "ای‌۵", "RRF": "آرآراف", "BERT": "برت", "RAG": "رگ",
    "Attention": "توجه", "seed": "بذر تصادفی", "train": "آموزش", "Dense": "متراکم", "Hybrid": "ترکیبی" };
  const display = options.rtlMode === false || !/[\u0600-\u06ff]/.test(content) ? content :
    content.replace(/Self-Attention|Macro-F1|Qwen2\.5|BM25|E5|RRF|BERT|RAG|Attention|seed|train|Dense|Hybrid/g, value => terms[value]);
  slide.addText(display, { x, y, w, h, fontFace: "Tahoma", fontSize: 19, color: COLORS.ink,
    align: "right", valign: "mid", margin: 0.05, breakLine: false, rtlMode: true, lang: "fa-IR", ...options });
}
function makeSlide(title, section) {
  const slide = pptx.addSlide();
  slide.background = { color: COLORS.background };
  text(slide, section, 0.55, 0.24, 3.5, 0.3, { fontSize: 11, color: COLORS.accent, align: "left" });
  text(slide, title, 0.75, 0.65, 11.85, 0.6, { fontSize: 28, bold: true });
  text(slide, String(slideList.length + 1).padStart(2, "0"), 0.55, 7.05, 0.5, 0.2,
    { fontSize: 10, color: COLORS.muted, align: "left" });
  slideList.push(slide);
  return slide;
}
function row(slide, label, value, y, color = COLORS.accent) {
  text(slide, label, 9.3, y, 3.0, 0.38, { fontSize: 17, rtlMode: false, lang: "en-US" });
  slide.addShape(pptx.ShapeType.rect, { x: 2.0, y: y + 0.06, w: 6.4 * value / 100, h: 0.28,
    line: { color }, fill: { color } });
  text(slide, value.toFixed(2) + "%", 0.75, y, 1.05, 0.38, { fontSize: 17, align: "left", rtlMode: false, lang: "en-US", color });
}
function body(slide, items) {
  items.forEach((item, index) => text(slide, item, 1.15, 1.75 + index * 0.88, 10.9, 0.64, { fontSize: 22 }));
}

let slide = makeSlide("تحلیل احساسات فارسی در SnappMood", "پروژهٔ کارشناسی ارشد");
text(slide, "مقایسهٔ BERT، Self-Attention و روش‌های بازیابی", 1.2, 2.25, 10.9, 0.7, { fontSize: 25, color: COLORS.accent });
text(slide, "نام دانشجو: .........................     نام استاد: .........................", 1.2, 4.2, 10.9, 0.6, { fontSize: 19 });

slide = makeSlide("مسئله و پرسش‌های پژوهش", "01 / مسئله");
body(slide, ["تشخیص احساس کلی نظر فارسی در دو کلاس مثبت و منفی",
  "آیا افزودن Self-Attention به طبقه‌بند سبک عملکرد را تغییر می‌دهد؟",
  "آیا بازیابی نمونه‌های مشابه به مدل مولد ثابت کمک می‌کند؟"]);

slide = makeSlide("داده و طراحی آزمایش", "02 / داده");
body(slide, ["۵۲٬۰۸۳ آموزش  |  ۸٬۳۳۰ اعتبارسنجی  |  ۹٬۰۲۵ آزمون",
  "پاک‌سازی مشترک و حذف متن‌های تکراری و هم‌پوشان",
  "انتخاب تنظیمات با اعتبارسنجی؛ سنجش روی آزمون هم‌ردیف",
  "نمایهٔ بازیابی فقط از دادهٔ آموزش ساخته می‌شود"]);

slide = makeSlide("Self-Attention: مقایسهٔ کنترل‌شده", "03 / روش");
body(slide, ["دو مدل سبک با تعبیه و سر طبقه‌بندی مشترک",
  "نسخهٔ دوم یک بلوک توجه چندسری اضافه می‌کند",
  "سه seed یکسان؛ انتخاب بهترین دوره با Macro-F1 اعتبارسنجی",
  "مدل Attention پارامترهای بیشتری دارد؛ اثر تعداد پارامتر جدا نشده است"]);

slide = makeSlide("RAG: چهار حالت یک مدل مولد", "04 / روش");
body(slide, ["بدون بازیابی  |  BM25  |  برداری E5  |  ترکیبی RRF",
  "هر روش بازیابی سه نمونهٔ برچسب‌دار از train ارائه می‌کند",
  "مدل Qwen2.5، دستور مشترک و تولید قطعی ثابت هستند",
  "پاسخ خارج از دو برچسب، خطا محسوب می‌شود"]);

slide = makeSlide("نتیجهٔ Self-Attention", "05 / نتایج");
row(slide, "MeanPool", Number(attention.MeanPool.f1_mean) * 100, 2.15, COLORS.muted);
row(slide, "SelfAttention", Number(attention.SelfAttention.f1_mean) * 100, 3.05);
text(slide, "اختلاف Macro-F1: ۸٫۶۲ واحد درصد", 2.1, 4.4, 9.6, 0.55, { fontSize: 23, color: COLORS.accent, bold: true });
text(slide, "بازهٔ اطمینان زوجی ۹۵٪: ۷٫۸۹ تا ۹٫۳۲", 2.1, 5.2, 9.6, 0.5, { fontSize: 19 });

slide = makeSlide("نتیجهٔ RAG روی آزمون", "06 / نتایج");
["NoRetrieval", "BM25", "Dense", "Hybrid"].forEach((name, index) =>
  row(slide, name, rag[name].macro_f1 * 100, 1.8 + index * 0.85, index === 0 ? COLORS.muted : COLORS.accent));
text(slide, "معیار: Macro-F1 درصد؛ اختلاف Dense و Hybrid جداگانه آزمون نشده است.", 1.1, 5.7, 11.0, 0.6, { fontSize: 16 });

slide = makeSlide("تفسیر آماری", "07 / تحلیل");
body(slide, ["۲٬۰۰۰ بازنمونه‌گیری زوجی بر اساس شناسه‌های مشترک آزمون",
  "مقایسهٔ Attention: میانگین اختلاف روی سه seed",
  "مک‌نمار با اصلاح هولم: چهار مقایسهٔ اصلی معنادارند",
  "مک‌نمار تفاوت درستی پیش‌بینی را می‌سنجد، نه خود Macro-F1"]);

slide = makeSlide("تحلیل خطا و هزینه", "08 / تحلیل");
body(slide, ["در RAG خطاهای کلاس مثبت بیشتر از کلاس منفی‌اند",
  "مدل بدون بازیابی ۳٬۷۸۳ نظر مثبت را منفی تشخیص داده است",
  "خروجی نامعتبر حذف نشده و در ارزیابی خطا محسوب می‌شود",
  "تأخیرها در مسیرها و نشست‌های متفاوت اندازه‌گیری شده‌اند"]);

slide = makeSlide("محدودیت‌ها و جمع‌بندی", "09 / جمع‌بندی");
body(slide, ["آزمون قبلاً دیده شده؛ تأیید مستقل به دادهٔ تازه نیاز دارد",
  "عضویت نمونه‌های بازیابی‌شده در train مستقلاً تأیید نشده است",
  "Attention و بازیابی نسبت به مبنای خود بهبود نشان دادند",
  "مقایسهٔ خانواده‌ها به‌تنهایی اثر معماری را جدا نمی‌کند"]);

slide = makeSlide("منابع اصلی", "10 / منابع");
[
  "Vaswani et al., Attention Is All You Need, 2017",
  "Devlin et al., BERT, NAACL 2019",
  "Lewis et al., Retrieval-Augmented Generation, NeurIPS 2020",
  "Robertson & Zaragoza, BM25, 2009  |  Cormack et al., RRF, 2009",
  "Wang et al., Multilingual E5, 2024  |  Qwen2.5, 2024",
  "ParsiAI / snappfood-sentiment-analysis"
].forEach((source, index) => text(slide, source, 1.15, 1.75 + index * 0.88, 10.9, 0.64,
  { fontSize: 19, align: "left", rtlMode: false, lang: "en-US" }));

if (layout) {
  for (const item of slideList) {
    layout.warnIfSlideHasOverlaps(item, pptx);
    layout.warnIfSlideElementsOutOfBounds(item, pptx);
  }
}
pptx.writeFile({ fileName: path.join(root, "docs", "snappmood-presentation.pptx") });
