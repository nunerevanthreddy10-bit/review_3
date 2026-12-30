import PDFDocument from "pdfkit";

const INK = "#191919", MUTED = "#666666", LINE = "#dddddd", UP = "#257de0", DOWN = "#ec4647";
const percent = (v) => `${Math.round(v * 100)}%`;
const signed = (v) => `${v >= 0 ? "+" : "-"}${Math.abs(v * 100).toFixed(1)}`;

/** The built-in PDF fonts only cover Western letters, so anything else is replaced. */
const safe = (text) => text.replace(/[^\x20-\x7e\u00a0-\u00ff]/g, "?");

const showValue = (f) => (f.feature === "research" ? (f.value ? "Yes" : "No") : String(f.value));

export function writeReport(stream, user, p) {
  const doc = new PDFDocument({ size: "A4", margin: 56, info: { Title: "AdmitAI admission estimate" } });
  doc.pipe(stream);
  const left = 56, width = 483;

  doc.font("Helvetica-Bold").fontSize(20).fillColor(INK).text("Admission estimate");
  const when = p.createdAt.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric", timeZone: "Asia/Kolkata" });
  doc.font("Helvetica").fontSize(10).fillColor(MUTED).text(`AdmitAI report for ${safe(user.name)}, ${when}`);
  if (p.target) doc.text(`Applying to: ${safe(p.target)}`);

  doc.moveDown(1.5).font("Helvetica-Bold").fontSize(44).fillColor(INK).text(percent(p.chance));
  doc.font("Helvetica").fontSize(11).text(
    `Estimated chance of admission. In testing, about 8 in 10 estimates were close enough that the true figure would be between ${percent(p.low)} and ${percent(p.high)}.`,
    { width });
  for (const w of p.warnings) doc.moveDown(0.4).fillColor(MUTED).text(`Note: ${w}`, { width });

  doc.moveDown(1.5).font("Helvetica-Bold").fontSize(13).fillColor(INK).text("What moved the estimate");
  doc.font("Helvetica").fontSize(10).fillColor(MUTED).text(
    `The average student in the training data gets ${percent(p.base)}. Each bar shows how many percentage points a factor added or took away.`,
    { width });
  doc.moveDown(0.8);

  const max = Math.max(...p.factors.map((f) => Math.abs(f.contribution)), 0.01);
  const zero = left + 300, reach = 120;
  let y = doc.y;
  for (const f of p.factors) {
    const length = (Math.abs(f.contribution) / max) * reach;
    const up = f.contribution >= 0;
    doc.fontSize(10).fillColor(INK).text(f.label, left, y + 3, { lineBreak: false });
    doc.fillColor(MUTED).text(showValue(f), left + 125, y + 3, { lineBreak: false });
    doc.rect(up ? zero : zero - length, y, length, 14).fill(up ? UP : DOWN);
    doc.fillColor(INK).text(signed(f.contribution), up ? zero + length + 5 : zero - length - 45, y + 3,
      { width: 40, align: up ? "left" : "right", lineBreak: false });
    y += 24;
  }
  doc.moveTo(zero, doc.y - 24 * p.factors.length + 8).lineTo(zero, y - 6).lineWidth(0.75).stroke(LINE);

  doc.fontSize(9).fillColor(MUTED).text(
    `Model: ${p.modelName}, trained on the public Graduate Admission dataset of 500 students. This is an estimate for guidance. `
    + "It is not an admission decision or a guarantee, and universities consider things this model does not see.",
    left, y + 24, { width });
  doc.end();
}
