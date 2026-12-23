const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const layout = process.env.SLIDES_LAYOUT_HELPER ? require(process.env.SLIDES_LAYOUT_HELPER) : null;

const root = path.resolve(__dirname, "..");
const out = path.join(root, "docs", "snappmood-presentation.pptx");
const C = { navy: "14263D", ink: "172B43", paper: "F5F7FA", teal: "087E86", pale: "DDEFF0", orange: "E66B2E", paleOrange: "FBEADE", gray: "657486", line: "DCE3EA", white: "FFFFFF" };
const font = "Tahoma";
const pptx = new pptxgen();
pptx.layout = "LAYOUT_WIDE";
pptx.rtlMode = true;
pptx.author = "SnappMood";
pptx.subject = "ارائهٔ پژوهش تحلیل احساسات فارسی";
pptx.title = "SnappMood | تحلیل احساسات فارسی";
pptx.lang = "fa-IR";
pptx.theme = { headFontFace: font, bodyFontFace: font, lang: "fa-IR" };
let n = 0;

function tx(s, t, o = {}) {
  s.addText(t, { isTextBox: true, margin: 0, fontFace: font, fontSize: 16, color: C.ink, align: "right", valign: "mid", rtlMode: true, lang: "fa-IR", ...o });
}
function latin(o = {}) { return { rtlMode: false, lang: "en-US", align: "left", ...o }; }
function box(s, x, y, w, h, fill = C.white) {
  s.addShape(pptx.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: C.line, width: 0.8 }, shadow: { type: "outer", color: "8897A7", blur: 4, offset: 1, angle: 90, opacity: 0.12 } });
}
function base(section, title) {
  n++;
  const s = pptx.addSlide(); s.background = { color: C.paper };
  s.addShape(pptx.ShapeType.roundRect, { x: 10.65, y: 0.28, w: 2.05, h: 0.36, rectRadius: 0.18, fill: { color: C.pale }, line: { color: C.pale, width: 0 } });
  tx(s, section, { x: 10.65, y: 0.28, w: 2.05, h: 0.36, fontSize: 10, color: C.teal, bold: true, align: "center" });
  tx(s, title, { x: 0.62, y: 0.78, w: 12.05, h: 0.68, fontSize: 28, bold: true });
  tx(s, String(n).padStart(2, "0"), { ...latin(), x: 0.62, y: 7.08, w: 0.5, h: 0.2, fontSize: 9, color: C.gray });
  tx(s, "SnappMood · پژوهش تحلیل احساسات فارسی", { x: 8, y: 7.08, w: 4.67, h: 0.2, fontSize: 9, color: C.gray });
  return s;
}
function note(s, text) { s.addNotes(text); }
function stat(s, x, y, w, value, label, color = C.orange) {
  box(s, x, y, w, 1.22);
  tx(s, value, { x: x + 0.08, y: y + 0.12, w: w - 0.16, h: 0.53, fontSize: 25, bold: true, color, align: "center" });
  tx(s, label, { x: x + 0.08, y: y + 0.72, w: w - 0.16, h: 0.34, fontSize: 11, color: C.gray, align: "center" });
}
function bullets(s, items, x, y, w, h, size = 14) {
  s.addText(items.map((text, i) => ({ text, options: { bullet: true, breakLine: i !== items.length - 1, paraSpaceAfter: 9 } })), { x, y, w, h, isTextBox: true, margin: 0, fontFace: font, fontSize: size, color: C.ink, align: "right", valign: "top", rtlMode: true, lang: "fa-IR" });
}
function bar(s, labels, values, x, y, w, h, max, colors) {
  s.addChart(pptx.ChartType.bar, [{ name: "Macro-F1", labels, values }], { x, y, w, h, barDir: "bar", barGapWidthPct: 55, chartColors: colors, showLegend: false, showTitle: false, showValue: true, dataLabelPosition: "outEnd", dataLabelColor: C.ink, dataLabelFontSize: 11, dataLabelFontFace: font, dataLabelFormatCode: "0.00", catAxisLabelFontFace: font, catAxisLabelFontSize: 11, catAxisLabelColor: C.ink, catAxisOrientation: "maxMin", catGridLine: { style: "none" }, valAxisLabelFontFace: font, valAxisLabelFontSize: 9, valAxisLabelColor: C.gray, valGridLine: { color: C.line, size: 0.5 }, valAxisMinVal: 0, valAxisMaxVal: max, valAxisMajorUnit: max / 4 });
}
function tbl(s, rows, x, y, w, widths, rowH = 0.52, fs = 11) {
  rows.forEach((row, rowIndex) => {
    let cellX = x;
    row.forEach((cell, columnIndex) => {
      const cellWidth = widths[columnIndex];
      const cellText = typeof cell === "string" ? cell : cell.text;
      const cellOptions = typeof cell === "string" ? {} : cell.options || {};
      s.addShape(pptx.ShapeType.rect, {
        x: cellX, y: y + rowIndex * rowH, w: cellWidth, h: rowH,
        fill: { color: cellOptions.fill?.color || C.white },
        line: { color: C.line, width: 0.7 },
      });
      tx(s, cellText, {
        x: cellX + 0.05, y: y + rowIndex * rowH + 0.03,
        w: cellWidth - 0.1, h: rowH - 0.06, fontSize: fs,
        color: cellOptions.color || C.ink, bold: Boolean(cellOptions.bold), align: "center",
        rtlMode: cellOptions.rtlMode ?? true, lang: cellOptions.lang || "fa-IR",
      });
      cellX += cellWidth;
    });
  });
}
const H = t => ({ text: t, options: { bold: true, color: C.teal, fill: { color: C.pale } } });
const D = (t, options = {}) => ({ text: t, options });

// 1
{
  n++; const s = pptx.addSlide(); s.background = { color: C.navy };
  s.addShape(pptx.ShapeType.ellipse, { x: 9.3, y: -1.4, w: 5.2, h: 5.2, fill: { color: C.orange, transparency: 82 }, line: { color: C.orange, transparency: 100 } });
  tx(s, "SnappMood", { ...latin(), x: 0.7, y: 0.6, w: 2, h: 0.4, fontSize: 15, bold: true, color: C.white });
  tx(s, "تحلیل احساسات نظرات فارسی اسنپ‌فود", { x: 0.9, y: 2, w: 11.5, h: 0.95, fontSize: 38, bold: true, color: C.white, align: "center" });
  tx(s, "مقایسهٔ ترنسفورمرها، خودتوجهی و بازیابی اطلاعات", { x: 0.9, y: 3.08, w: 11.5, h: 0.5, fontSize: 20, color: "FBEADE", align: "center" });
  ["مدل‌های ترنسفورمر", "طبقه‌بند سبک + خودتوجهی", "مدل مولد + بازیابی"].forEach((t, i) => { const x = 2.1 + i * 3.05; s.addShape(pptx.ShapeType.roundRect, { x, y: 4.25, w: 2.75, h: 0.52, rectRadius: 0.2, fill: { color: "233C57" }, line: { color: "3A526B", width: 0.6 } }); tx(s, t, { x, y: 4.25, w: 2.75, h: 0.52, fontSize: 12, color: C.white, align: "center" }); });
  tx(s, "ارائه‌دهنده: ...............     استاد راهنما: ...............     دی ۱۴۰۵", { x: 0.9, y: 5.9, w: 11.5, h: 0.4, fontSize: 13, color: "B9C5D1", align: "center" });
  note(s, "سلام و وقت بخیر. این ارائه دربارهٔ تحلیل احساسات نظرات فارسی اسنپ‌فود است. سه آزمایش را مرور می‌کنم: مقایسهٔ مدل‌های ترنسفورمر، سنجش اثر خودتوجهی در یک طبقه‌بند سبک، و سنجش بازیابی نمونه‌های مشابه برای یک مدل مولد. تمرکز ارائه روی طراحی مقایسه و نتایج اجرای کامل است. (۵۰ ثانیه)");
}
// 2
{
  const s = base("نقشهٔ راه", "از مسئله تا نتیجه در سه آزمایش");
  const items = [["۱", "مدل‌های زبانی", "دقت در برابر هزینه"], ["۲", "خودتوجهی", "آیا یک بلوک کمک می‌کند؟"], ["۳", "بازیابی", "آیا نمونهٔ مشابه مفید است؟"]];
  items.forEach(([num, title, desc], i) => { const x = 8.9 - i * 4.15; box(s, x, 2.15, 3.85, 2.4); tx(s, num, { x: x + 0.15, y: 2.38, w: 3.55, h: 0.48, fontSize: 26, color: C.orange, bold: true, align: "center" }); tx(s, title, { x: x + 0.15, y: 2.98, w: 3.55, h: 0.44, fontSize: 17, bold: true, align: "center" }); tx(s, desc, { x: x + 0.15, y: 3.55, w: 3.55, h: 0.5, fontSize: 12, color: C.gray, align: "center" }); });
  tx(s, "داده و پروتکل مشترک، مبنای تفسیر منصفانهٔ نتایج هستند.", { x: 0.8, y: 5.3, w: 11.8, h: 0.45, fontSize: 15, color: C.teal, bold: true, align: "center" });
  note(s, "ارائه را در سه آزمایش پیش می‌برم. ابتدا خانوادهٔ مدل‌های زبانی و خط پایه را مقایسه می‌کنم. سپس سراغ مقایسهٔ کنترل‌شدهٔ طبقه‌بند سبک با و بدون خودتوجهی می‌روم. در بخش سوم، بازیابی را به یک مدل مولد ثابت اضافه می‌کنم. پیش از آن، داده و قواعد مشترک را روشن می‌کنم. (۵۵ ثانیه)");
}
// 3
{
  const s = base("مسئله", "سه پرسش پژوهش");
  const qs = ["کدام مدل ترنسفورمر روی نظر فارسی بهتر عمل می‌کند؟", "آیا افزودن خودتوجهی، طبقه‌بند سبک را بهبود می‌دهد؟", "آیا بازیابی مثال‌های مشابه، مدل مولد را دقیق‌تر می‌کند؟"];
  qs.forEach((q, i) => { const y = 1.8 + i * 1.5; box(s, 1.0, y, 11.25, 1.2); s.addShape(pptx.ShapeType.ellipse, { x: 11.5, y: y + 0.28, w: 0.58, h: 0.58, fill: { color: C.orange }, line: { color: C.orange, width: 0 } }); tx(s, String(i + 1), { ...latin(), x: 11.5, y: y + 0.28, w: 0.58, h: 0.58, fontSize: 16, bold: true, color: C.white, align: "center" }); tx(s, q, { x: 1.35, y: y + 0.15, w: 9.8, h: 0.9, fontSize: 17 }); });
  note(s, "هدف، برچسب‌گذاری احساس کلی هر نظر در دو کلاس مثبت و منفی است. سه پرسش پروژه را هدایت می‌کنند: انتخاب مدل ترنسفورمر، ارزش خودتوجهی در مدلی سبک‌تر، و فایدهٔ نمونه‌های بازیابی‌شده برای مدل مولد. بخش دوم و سوم مقایسه‌های کنترل‌شده‌تری هستند، چون در هر کدام یک عامل اصلی تغییر می‌کند. (۱ دقیقه و ۱۵ ثانیه)");
}
// 4
{
  const s = base("داده", "داده، پاک‌سازی و ارزیابی");
  stat(s, 8.9, 1.8, 3.7, "۵۲٬۰۸۳", "نمونهٔ آموزش"); stat(s, 4.75, 1.8, 3.7, "۸٬۳۳۰", "نمونهٔ اعتبارسنجی", C.teal); stat(s, 0.6, 1.8, 3.7, "۹٬۰۲۵", "نمونهٔ آزمون", C.teal);
  box(s, 6.78, 3.35, 5.82, 2.65); tx(s, "پاک‌سازی مشترک", { x: 7, y: 3.55, w: 5.4, h: 0.4, fontSize: 16, color: C.teal, bold: true }); bullets(s, ["نرمال‌سازی فارسی برای همهٔ مدل‌ها", "حذف تکراری و برچسب متناقض", "حذف هم‌پوشانی بین بخش‌ها"], 7, 4.05, 5.3, 1.7, 13);
  box(s, 0.6, 3.35, 5.82, 2.65); tx(s, "قواعد ارزیابی", { x: 0.82, y: 3.55, w: 5.4, h: 0.4, fontSize: 16, color: C.teal, bold: true }); bullets(s, ["انتخاب epoch با Macro-F1 اعتبارسنجی", "ترتیب ثابت برای پیش‌بینی‌های هم‌ردیف", "نتایج این ارائه فقط از FULL"], 0.82, 4.05, 5.3, 1.7, 13);
  note(s, "داده به سه بخش آموزش، اعتبارسنجی و آزمون تقسیم شده است. پاک‌سازی شامل یکسان‌سازی شکل حروف و فاصله‌ها، حذف موارد تکراری و برچسب‌های متناقض و جلوگیری از هم‌پوشانی متن‌ها بین بخش‌هاست. انتخاب epoch با Macro-F1 اعتبارسنجی انجام شده. پیش‌بینی‌ها ترتیب مشترک دارند تا مقایسهٔ زوجی معنی‌دار باشد. (۱ دقیقه و ۲۵ ثانیه)");
}
// 5
{
  const s = base("روش اول", "مدل‌های ترنسفورمر و خط پایه");
  const rows = [[H("مدل"), H("پارامتر، میلیون"), H("توکن/واژه"), H("قطع‌شده در ۱۲۸")], [D("XLM-R"), D("۲۷۸٫۰"), D("۱٫۵۰"), D("۰٫۴۹٪")], [D("ParsBERT"), D("۱۶۲٫۸"), D("۱٫۲۳"), D("۰٫۲۱٪")], [D("mBERT"), D("۱۷۷٫۹"), D("۱٫۹۷"), D("۱٫۶۲٪")], [D("DistilBERT"), D("۱۳۵٫۳"), D("۱٫۹۷"), D("۱٫۶۲٪")], [D("TF-IDF + LR"), D("—"), D("—"), D("—")]];
  tbl(s, rows, 0.8, 1.85, 11.7, [3.4, 2.6, 2.6, 3.1], 0.55, 12);
  tx(s, "تنظیمات چهار مدل: طول ورودی ۱۲۸ · نرخ یادگیری ۰٫۰۰۰۰۲ · سه دوره · دستهٔ ۳۲تایی · سه بذر", { x: 0.8, y: 5.65, w: 11.7, h: 0.4, fontSize: 13, color: C.teal, bold: true });
  tx(s, "مدل‌ها پیش‌آموزش متفاوت دارند؛ این جدول آزمون اثر یک مؤلفهٔ معماری نیست.", { x: 0.8, y: 6.12, w: 11.7, h: 0.4, fontSize: 12, color: C.gray });
  note(s, "چهار مدل ترنسفورمر با تنظیمات آموزشی یکسان ارزیابی شدند: ParsBERT، mBERT، DistilBERT و XLM-R. خط پایهٔ TF-IDF و رگرسیون لجستیک هم اضافه شد. تفاوت تعداد توکن به‌ازای واژه نشان می‌دهد توکن‌سازی فارسی بین مدل‌ها فرق دارد. چون معماری و پیش‌آموزش مدل‌ها متفاوت است، این آزمایش برای انتخاب مدل مناسب است و اثر یک جزء را به‌تنهایی ثابت نمی‌کند. (۱ دقیقه و ۲۵ ثانیه)");
}
// 6
{
  const s = base("نتایج مدل‌ها", "دقیق‌ترین: XLM-R · سریع‌ترین: DistilBERT");
  bar(s, ["XLM-R", "ParsBERT", "mBERT", "DistilBERT", "TF-IDF + LR"], [87.78, 87.21, 87.07, 86.85, 86.05], 0.55, 1.75, 6.5, 4.45, 100, [C.orange, C.teal, C.teal, C.teal, C.gray]);
  stat(s, 7.45, 1.9, 2.4, "۸۷٫۷۸٪", "اف‌۱ ماکرو، XLM-R"); stat(s, 10.05, 1.9, 2.4, "۸۶٫۰۵٪", "اف‌۱ ماکرو، خط پایه", C.gray);
  stat(s, 7.45, 3.35, 2.4, "۴٫۵۱", "میلی‌ثانیه، DistilBERT", C.teal); stat(s, 10.05, 3.35, 2.4, "۱٬۲۴۵", "نظر در ثانیه، دستهٔ ۶۴تایی", C.teal);
  tx(s, "اختلاف پارس‌برت و ام‌برت در هیچ‌یک از سه بذر معنادار نبود.", { x: 7.45, y: 5, w: 5, h: 0.85, fontSize: 12, color: C.gray, valign: "top" });
  note(s, "XLM-R بهترین Macro-F1 را با ۸۷٫۷۸ درصد ثبت کرد. ParsBERT و mBERT نزدیک‌اند و آزمون مک‌نمار اختلافشان را در هیچ‌یک از سه seed معنادار نشان نداد. خط پایه هم به ۸۶٫۰۵ درصد رسید. از نظر سرعت، DistilBERT سریع‌ترین بود: ۴٫۵۱ میلی‌ثانیه برای یک نظر و حدود ۱٬۲۴۵ نظر در ثانیه با batch شصت‌وچهار. بنابراین انتخاب به اولویت دقت یا هزینه بستگی دارد. (۱ دقیقه و ۴۰ ثانیه)");
}
// 7
{
  const s = base("تحلیل خطا", "نفی و تضاد هنوز دشوارند");
  const rows = [[H("مدل"), H("بدون نفی، خطا٪"), H("با نفی، خطا٪"), H("بدون تضاد، خطا٪"), H("با تضاد، خطا٪")], [D("ParsBERT"), D("۱۱٫۵"), D("۱۵٫۹"), D("۱۰٫۹"), D("۱۶٫۱")], [D("mBERT"), D("۱۱٫۷"), D("۱۶٫۴"), D("۱۱٫۰"), D("۱۶٫۹")], [D("DistilBERT"), D("۱۱٫۹"), D("۱۶٫۹"), D("۱۱٫۴"), D("۱۶٫۸")], [D("XLM-R"), D("۱۱٫۱"), D("۱۵٫۵"), D("۱۰٫۶"), D("۱۵٫۵")]];
  tbl(s, rows, 0.6, 1.85, 12.1, [2.2, 2.45, 2.45, 2.5, 2.5], 0.58, 11.5);
  box(s, 0.8, 5.25, 11.7, 1.0, C.paleOrange);
  tx(s, "نمونهٔ برچسب مشکوک: «غذا سرد و با تاخیر به دستمان رسید» با برچسب مثبت", { x: 1.05, y: 5.43, w: 11.2, h: 0.58, fontSize: 14, color: C.ink });
  note(s, "تحلیل خطا نشان می‌دهد نظرات دارای نفی یا تضاد نرخ خطای بیشتری دارند؛ برای نمونه نرخ خطای XLM-R در نظرهای بدون نفی ۱۱٫۱ درصد و با نفی ۱۵٫۵ درصد است. در مرور کیفی، نمونه‌هایی از برچسب مشکوک و احساس ترکیبی دیده شد. این نمونه‌ها برای تشخیص الگو هستند، نه اصلاح برچسب آزمون یا تغییر تنظیمات مدل. (۱ دقیقه و ۱۰ ثانیه)");
}
// 8
{
  const s = base("روش دوم", "آزمایش کنترل‌شدهٔ خودتوجهی");
  box(s, 6.85, 1.9, 5.65, 2.7); tx(s, "MeanPool", { x: 7.1, y: 2.15, w: 5.15, h: 0.45, fontSize: 19, bold: true, color: C.teal, align: "center" }); tx(s, "تعبیهٔ واژه‌ها → میانگین → طبقه‌بندی", { x: 7.1, y: 2.9, w: 5.15, h: 0.6, fontSize: 14, align: "center" }); tx(s, "۱٬۲۸۸٬۴۵۰ پارامتر", { x: 7.1, y: 3.75, w: 5.15, h: 0.38, fontSize: 12, color: C.gray, align: "center" });
  box(s, 0.8, 1.9, 5.65, 2.7); tx(s, "SelfAttention", { x: 1.05, y: 2.15, w: 5.15, h: 0.45, fontSize: 19, bold: true, color: C.orange, align: "center" }); tx(s, "تعبیه → خودتوجهی چندسری → میانگین → طبقه‌بندی", { x: 1.05, y: 2.9, w: 5.15, h: 0.6, fontSize: 14, align: "center" }); tx(s, "۱٬۳۰۵٬۰۹۰ پارامتر · فقط ۱٫۳٪ بیشتر", { x: 1.05, y: 3.75, w: 5.15, h: 0.38, fontSize: 12, color: C.gray, align: "center" });
  tx(s, "توکن‌ساز، طبقه‌بندی، تنظیمات و بذرهای ۴۲، ۴۳ و ۴۴ در هر دو نسخه یکسان‌اند.", { x: 0.8, y: 5.2, w: 11.7, h: 0.5, fontSize: 14, color: C.teal, bold: true, align: "center" });
  note(s, "برای جدا کردن اثر خودتوجهی، دو طبقه‌بند سبک با ساختار یکسان ساختم. نسخهٔ پایه، تعبیه‌ها را میانگین می‌گیرد. نسخهٔ دوم فقط یک بلوک خودتوجهی چندسری اضافه دارد. تعداد پارامترها حدود ۱٫۳ درصد بیشتر است و تنظیمات آموزش، توکنایزر و seedها ثابت‌اند. این طراحی امکان نسبت دادن اختلاف به بلوک اضافه‌شده را بهتر فراهم می‌کند. (۱ دقیقه و ۲۵ ثانیه)");
}
// 9
{
  const s = base("نتایج خودتوجهی", "خودتوجهی ۸٫۶۲ واحد درصد بهبود داد");
  bar(s, ["MeanPool", "SelfAttention"], [65.17, 73.79], 0.65, 1.8, 5.8, 4.25, 100, [C.gray, C.orange]);
  stat(s, 6.85, 1.9, 2.65, "۸٫۶۲", "واحد درصد بهبود اف‌۱ ماکرو");
  box(s, 9.75, 1.9, 2.65, 1.22); tx(s, "۷٫۸۹     تا     ۹٫۳۲", { x: 9.85, y: 2.02, w: 2.45, h: 0.53, fontSize: 17, bold: true, color: C.teal, align: "center" }); tx(s, "بازهٔ اطمینان ۹۵٪", { x: 9.85, y: 2.62, w: 2.45, h: 0.32, fontSize: 10.5, color: C.gray, align: "center" });
  stat(s, 6.85, 3.35, 2.65, "۶۸۰", "فقط مدل پایه درست", C.teal); stat(s, 9.75, 3.35, 2.65, "۱٬۵۶۶", "فقط مدل دارای توجه درست", C.teal);
  tx(s, "میانهٔ تأخیر: مبنا نیم میلی‌ثانیه؛ مدل دارای توجه یک میلی‌ثانیه.", { x: 6.85, y: 5.05, w: 5.55, h: 0.5, fontSize: 12, color: C.gray });
  note(s, "Macro-F1 از ۶۵٫۱۷ درصد در MeanPool به ۷۳٫۷۹ درصد در SelfAttention رسیده است؛ اختلاف ۸٫۶۲ واحد درصد است. بازهٔ اطمینان بوت‌استرپ زوجی ۹۵ درصد از ۷٫۸۹ تا ۹٫۳۲ است. درستی پیش‌بینی هم به نفع نسخهٔ جدید است: ۱٬۵۶۶ نمونه فقط توسط مدل دارای توجه درست و ۶۸۰ نمونه فقط توسط مبنا درست شده‌اند. میانهٔ تأخیر تقریباً دو برابر است، از نیم به یک میلی‌ثانیه. (۱ دقیقه و ۳۵ ثانیه)");
}
// 10
{
  const s = base("روش سوم", "بازیابی نمونه‌های مشابه برای مدل مولد");
  const steps = [["نظر ورودی", "متن فارسی"], ["بازیابی", "BM25 / E5 / RRF"], ["سه نمونه", "از آموزش، با برچسب"], ["مدل مولد", "Qwen2.5"], ["پیش‌بینی", "مثبت یا منفی"]];
  steps.forEach(([a, b], i) => { const x = 10.75 - i * 2.42; box(s, x, 2.05, 2.05, 1.7); tx(s, a, { x: x + 0.08, y: 2.3, w: 1.89, h: 0.45, fontSize: 14, bold: true, align: "center", color: i === 1 ? C.orange : C.teal }); tx(s, b, { ...([1, 3].includes(i) ? latin() : {}), x: x + 0.1, y: 2.95, w: 1.85, h: 0.55, fontSize: 10.5, color: C.gray, align: "center" }); if (i < 4) s.addShape(pptx.ShapeType.leftArrow, { x: x - 0.34, y: 2.75, w: 0.3, h: 0.23, fill: { color: C.orange }, line: { color: C.orange, width: 0 } }); });
  const modes = [["No retrieval", "Review text only"], ["Lexical", "BM25"], ["Dense", "E5"], ["Hybrid", "RRF"]];
  modes.forEach(([a, b], i) => { const x = 9.75 - i * 3.0; box(s, x, 4.65, 2.7, 1.15); tx(s, a, { ...latin(), x: x + 0.1, y: 4.82, w: 2.5, h: 0.35, fontSize: 14, bold: true, align: "center" }); tx(s, b, { ...latin(), x: x + 0.1, y: 5.23, w: 2.5, h: 0.3, fontSize: 11, color: C.gray, align: "center" }); });
  note(s, "در آزمایش سوم، مدل مولد Qwen2.5-1.5B-Instruct در همهٔ حالت‌ها ثابت است. تفاوت در زمینهٔ ورودی است: بدون بازیابی یا با سه نمونهٔ برچسب‌دار که از آموزش بازیابی شده‌اند. سه روش بازیابی شامل BM25 واژه‌ای، E5 برداری و ترکیب رتبه‌ها با RRF است. خروجی باید یکی از دو برچسب باشد. (۱ دقیقه و ۳۵ ثانیه)");
}
// 11
{
  const s = base("پروتکل بازیابی", "تنظیمات ثابت و منشأ نمونه‌ها");
  const cards = [["نمایه از آموزش", "۵۲٬۰۸۳ نظر"], ["تعداد مثال ثابت", "سه نمونه برای هر نظر"], ["ادغام رتبه‌ها", "۳۰ رتبهٔ نخست هر نمایه"], ["بودجهٔ زمینه", "نظر ۱۶۰، مثال ۸۰ توکن"], ["تولید قطعی", "حداکثر ۸ توکن خروجی"], ["ارزیابی", "اعتبارسنجی، سپس آزمون"]];
  cards.forEach(([a, b], i) => { const col = i % 3, row = Math.floor(i / 3), x = 8.85 - col * 4.12, y = 1.85 + row * 1.65; box(s, x, y, 3.8, 1.35); tx(s, a, { x: x + 0.16, y: y + 0.14, w: 3.48, h: 0.4, fontSize: 14, bold: true, color: C.teal }); tx(s, b, { x: x + 0.16, y: y + 0.62, w: 3.48, h: 0.5, fontSize: 12, color: C.gray }); });
  tx(s, "ساخت نمایهٔ واژه‌ای: ۱٫۸۵ ثانیه · ساخت نمایهٔ برداری: ۸۵٫۰۵ ثانیه", { x: 0.8, y: 5.55, w: 11.7, h: 0.4, fontSize: 13, color: C.gray, align: "center" });
  note(s, "نمایهٔ بازیابی فقط از دادهٔ آموزش ساخته شد. هر روش سه نمونه می‌دهد، مدل ثابت است، دستور و رمزگشایی مشترک‌اند. RRF روی سی رتبهٔ نخست هر نمایه اعمال می‌شود. زمان ساخت نمایه را از زمان پاسخ هر نظر جدا گزارش می‌کنم؛ ساخت نمایهٔ برداری در این اجرا حدود ۸۵ ثانیه بوده است. تنظیمات روی اعتبارسنجی تثبیت و بعد آزمون اجرا شده است. (۱ دقیقه و ۱۰ ثانیه)");
}
// 12
{
  const s = base("نتایج بازیابی", "بازیابی تا ۲۱٫۸۳ واحد درصد بهبود داد");
  bar(s, ["بدون بازیابی", "واژه‌ای", "برداری", "ترکیبی"], [48.65, 69.21, 70.39, 70.48], 0.55, 1.8, 6.3, 4.4, 80, [C.gray, C.teal, C.teal, C.orange]);
  const rows = [[H("روش"), H("مثبت"), H("منفی")], [D("بدون بازیابی"), D("۲۶٫۸۳"), D("۷۰٫۴۸")], [D("واژه‌ای"), D("۶۱٫۹۱"), D("۷۶٫۵۱")], [D("برداری"), D("۶۳٫۸۱"), D("۷۶٫۹۷")], [D("ترکیبی"), D("۶۳٫۸۹"), D("۷۷٫۰۸")]];
  tbl(s, rows, 7.2, 2.0, 5.25, [2.25, 1.5, 1.5], 0.52, 11.5);
  tx(s, "بالاترین میانگین برای روش ترکیبی است؛ اختلافش با روش برداری جداگانه آزمون نشده.", { x: 7.2, y: 5.05, w: 5.25, h: 0.72, fontSize: 12, color: C.gray, valign: "top" });
  note(s, "نتیجهٔ اصلی RAG: بدون بازیابی Macro-F1 برابر ۴۸٫۶۵ درصد است. BM25 آن را به ۶۹٫۲۱ می‌رساند، Dense به ۷۰٫۳۹ و Hybrid به ۷۰٫۴۸. بیشترین تغییر برای کلاس مثبت است؛ F1 آن از ۲۶٫۸۳ به ۶۳٫۸۹ می‌رسد. Hybrid بالاترین عدد را دارد، اما اختلاف کم آن با Dense را جداگانه آزمون نکرده‌ام و ادعای برتری قطعی بین این دو نمی‌کنم. (۱ دقیقه و ۴۰ ثانیه)");
}
// 13
{
  const s = base("تحلیل آماری", "مقایسه‌های زوجی و معنی‌داری");
  const pValue = value => D(value, { rtlMode: false, lang: "en-US" });
  const rows = [[H("مقایسه"), H("اختلاف اف‌۱ ماکرو"), H("کران پایین"), H("کران بالا"), H("مقدار اصلاح‌شده")], [D("توجه در برابر میانگین‌گیری"), D("۸٫۶۲"), D("۷٫۸۹"), D("۹٫۳۲"), pValue("6.5e-80")], [D("واژه‌ای در برابر بدون بازیابی"), D("۲۰٫۵۵"), D("۱۹٫۵۱"), D("۲۱٫۵۹"), pValue("6.8e-178")], [D("برداری در برابر بدون بازیابی"), D("۲۱٫۷۴"), D("۲۰٫۶۹"), D("۲۲٫۸۵"), pValue("3.25e-189")], [D("ترکیبی در برابر بدون بازیابی"), D("۲۱٫۸۳"), D("۲۰٫۷۴"), D("۲۲٫۸۹"), pValue("9.04e-194")]];
  tbl(s, rows, 0.65, 1.85, 12, [3.65, 2.0, 1.85, 1.85, 2.65], 0.58, 10.5);
  bullets(s, ["۲٬۰۰۰ بازنمونه‌گیری زوجی روی شناسه‌های آزمون", "اصلاح هولم برای چهار مقایسهٔ اصلی", "مک‌نمار تفاوت درستی را می‌سنجد، نه اف‌۱ ماکرو"], 0.9, 5.1, 11.5, 1.2, 13);
  note(s, "برای چهار مقایسهٔ اصلی، بازهٔ اطمینان با دو هزار بازنمونه‌گیری زوجی و شناسه‌های مشترک محاسبه شده است. اصلاح هولم برای آزمون‌های مک‌نمار اعمال شد. همهٔ مقایسه‌ها با مبنای مربوط معنادارند. اما مک‌نمار تفاوت تعداد پیش‌بینی‌های درست را می‌سنجد؛ اختلاف Macro-F1 را مستقیم آزمون نمی‌کند. (۱ دقیقه و ۱۰ ثانیه)");
}
// 14
{
  const s = base("هزینه و محدودیت", "دقت بیشتر، هزینه و احتیاط بیشتر");
  box(s, 8.85, 1.85, 3.8, 3.6); tx(s, "خطاهای بازیابی", { x: 9.05, y: 2.05, w: 3.4, h: 0.4, fontSize: 16, bold: true, color: C.orange }); bullets(s, ["بدون بازیابی: ۳٬۷۸۳ مثبت به‌اشتباه منفی", "روش واژه‌ای: همین خطا ۲٬۳۴۹", "خروجی نامعتبر حذف نشده"], 9.05, 2.58, 3.4, 2.4, 12);
  box(s, 4.75, 1.85, 3.8, 3.6); tx(s, "تأخیر ثبت‌شده", { x: 4.95, y: 2.05, w: 3.4, h: 0.4, fontSize: 16, bold: true, color: C.teal }); bullets(s, ["بدون بازیابی: ۱۱۰ میلی‌ثانیه", "روش ترکیبی: میانه ۱۵۹ میلی‌ثانیه", "نشست‌های متفاوت؛ قیاس سرعت محدود"], 4.95, 2.58, 3.4, 2.4, 12);
  box(s, 0.65, 1.85, 3.8, 3.6); tx(s, "محدودیت اصلی", { x: 0.85, y: 2.05, w: 3.4, h: 0.4, fontSize: 16, bold: true, color: C.teal }); bullets(s, ["آزمون قبلاً مشاهده شده", "عضویت بازیابی در آموزش مستقلاً تأیید نشده", "دادهٔ دوکلاسه، پیچیدگی احساس را کم می‌کند"], 0.85, 2.58, 3.4, 2.4, 12);
  note(s, "بازیابی خطای مثبت‌هایی را که به منفی تبدیل شده‌اند کم کرده است، اما هزینهٔ تأخیر را بالا می‌برد. زمان‌ها بین نشست‌های متفاوت اندازه‌گیری شدند، پس مقایسهٔ سرعت فقط توصیفی است. محدودیت‌های مهم‌تر: آزمون قبلاً مشاهده شده و عضویت مستقل شناسه‌های بازیابی‌شده در train از فایل خروجی تأیید نشده. بنابراین برای نتیجهٔ تأییدی، آزمون تازه لازم است. (۱ دقیقه و ۳۰ ثانیه)");
}
// 15
{
  const s = base("جمع‌بندی", "سه نتیجه و مسیر ادامه");
  const vals = [["مدل‌های زبانی", "۸۷٫۷۸٪، XLM-R", "DistilBERT سریع‌تر"], ["خودتوجهی", "۸٫۶۲ واحد درصد بهبود", "با تغییر ساختاری کوچک"], ["بازیابی", "۲۰ تا ۲۲ واحد درصد بهبود", "در برابر نبود بازیابی"]];
  vals.forEach(([a, b, c], i) => { const x = 8.85 - i * 4.12; box(s, x, 1.85, 3.8, 1.8); tx(s, a, { x: x + 0.15, y: 2.02, w: 3.5, h: 0.38, fontSize: 15, bold: true, color: C.teal, align: "center" }); tx(s, b, { x: x + 0.15, y: 2.5, w: 3.5, h: 0.42, fontSize: 14, bold: true, align: "center" }); tx(s, c, { x: x + 0.15, y: 3.0, w: 3.5, h: 0.35, fontSize: 11, color: C.gray, align: "center" }); });
  box(s, 0.8, 4.25, 11.7, 1.65, C.pale); tx(s, "گام بعدی: آزمون تازه، ارزیابی هزینه–دقت، و رسیدگی ویژه به نفی و تضاد", { x: 1.1, y: 4.65, w: 11.1, h: 0.65, fontSize: 17, bold: true, color: C.ink, align: "center" });
  note(s, "جمع‌بندی: در مقایسهٔ مدل‌ها XLM-R دقیق‌ترین و DistilBERT سریع‌ترین بود. در آزمایش کنترل‌شده، خودتوجهی بهبود معناداری ایجاد کرد. در آزمایش مدل مولد، بازیابی هر سه روش را نسبت به نبود بازیابی بهتر کرد، ولی اختلاف Dense و Hybrid روشن نیست. ادامهٔ کار باید با آزمون تازه و ارزیابی مشترک هزینه و دقت انجام شود. ممنون از توجه شما. (۱ دقیقه و ۱۵ ثانیه)");
}
// 16 references
{
  const s = base("منابع", "مقاله‌ها و دادهٔ استفاده‌شده");
  const refs = [
    "Vaswani et al. (2017), Attention Is All You Need, arXiv:1706.03762",
    "Devlin et al. (2019), BERT, arXiv:1810.04805",
    "Farahani et al. (2020), ParsBERT, arXiv:2005.12515",
    "Sanh et al. (2019), DistilBERT, arXiv:1910.01108",
    "Conneau et al. (2020), XLM-R, arXiv:1911.02116",
    "Lewis et al. (2020), Retrieval-Augmented Generation, arXiv:2005.11401",
    "Robertson & Zaragoza (2009), BM25 and Beyond",
    "Cormack et al. (2009), Reciprocal Rank Fusion",
    "Wang et al. (2024), Multilingual E5, arXiv:2402.05672",
    "Qwen Team (2024), Qwen2.5 Technical Report, arXiv:2412.15115",
    "ParsiAI, snappfood-sentiment-analysis dataset card",
  ];
  refs.forEach((r, i) => { const col = i < 6 ? 0 : 1, row = i < 6 ? i : i - 6; tx(s, r, { ...latin(), x: col === 0 ? 0.8 : 6.85, y: 1.75 + row * 0.66, w: 5.75, h: 0.56, fontSize: 10.5 }); });
  tx(s, "PDF مقاله‌ها: docs/papers/ · راهنمای گفتار: docs/presentation-guide-fa.md", { x: 0.8, y: 6.48, w: 11.7, h: 0.35, fontSize: 11.5, color: C.teal, align: "center" });
  note(s, "منابع این اسلاید مستقیماً به اجزای به‌کاررفته در پروژه مربوط‌اند: مدل‌های مقایسه‌شده، خودتوجهی، بازیاب‌ها، مدل مولد و دیتاست. مقالهٔ Lewis فقط منبع زمینه‌ای برای ایدهٔ RAG است؛ پیاده‌سازی پروژه معماری آموزش‌دیدهٔ همان مقاله نیست. نسخه‌های PDF در پوشهٔ docs/papers ذخیره شده‌اند. راهنمای گفتار، متن هر اسلاید و زمان‌بندی را جداگانه در اختیار می‌گذارد.");
}

if (layout) {
  for (const slide of pptx._slides) {
    layout.warnIfSlideHasOverlaps(slide, pptx);
    layout.warnIfSlideElementsOutOfBounds(slide, pptx);
  }
}

pptx.writeFile({ fileName: out }).then(() => console.log(`ok ${n} slides -> ${out}`));
