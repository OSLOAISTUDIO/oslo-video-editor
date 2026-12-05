// Gera DOCX e PDF a partir de um Markdown de docs/ (fonte única).
// Uso: node docs/build.js [SPEC.md OSLO-Video-Spec] [--pdf-only]   (pacote npm "docx"; PDF via Chrome headless)
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");
const d = require("docx");

const DIR = __dirname;
const args = process.argv.slice(2).filter((a) => !a.startsWith("--"));
const SRC = args[0] || "SPEC.md", OUT = args[1] || "OSLO-Video-Spec", PDF_ONLY = process.argv.includes("--pdf-only");
const md = fs.readFileSync(path.join(DIR, SRC), "utf8").split("\n");

// ---------- parse único em blocos
const first = md.findIndex((l) => l.startsWith("## "));
const title = md.find((l) => l.startsWith("# ")).slice(2);
const subtitle = md.slice(0, first).filter((l) => l.trim() && !l.startsWith("# "));
const blocks = [];
for (let i = first; i < md.length; i++) {
  const l = md[i];
  if (l.startsWith("```")) {
    const lines = [];
    while (++i < md.length && !md[i].startsWith("```")) lines.push(md[i]);
    blocks.push({ t: "code", lines });
  } else if (l.startsWith("> ")) blocks.push({ t: "note", s: l.slice(2) });
  else if (l.startsWith("|")) {
    const rows = [];
    while (i < md.length && md[i].startsWith("|")) rows.push(md[i++]);
    i--;
    blocks.push({ t: "table", rows: rows.filter((r) => !/^\|[\s:|-]+\|$/.test(r)).map((r) => r.slice(1, -1).split("|").map((c) => c.trim())) });
  } else if (l.startsWith("### ")) blocks.push({ t: "h2", s: l.slice(4) });
  else if (l.startsWith("## ")) blocks.push({ t: "h1", s: l.slice(3) });
  else if (l.startsWith("- ")) blocks.push({ t: "ul", s: l.slice(2) });
  else if (/^\d+\. /.test(l)) blocks.push({ t: "ol", n: parseInt(l), s: l.replace(/^\d+\. /, "") });
  else if (l.trim()) blocks.push({ t: "p", s: l });
}
const toc = blocks.filter((b) => b.t === "h1").map((b) => b.s);
const split = (s) => s.split(/(\*\*[^*]+\*\*|`[^`]+`)/).filter(Boolean);

// ---------- DOCX
const W = 9026; // largura útil A4, margens de 1" (DXA)
const runs = (s, base = {}) => split(s).map((t) =>
  t.startsWith("**") ? new d.TextRun({ ...base, text: t.slice(2, -2), bold: true })
  : t.startsWith("`") ? new d.TextRun({ ...base, text: t.slice(1, -1), font: "Courier New", size: 18 })
  : new d.TextRun({ ...base, text: t }));
const bd = { style: d.BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
function table(rows) {
  const n = rows[0].length, cw = Math.floor(W / n);
  return new d.Table({
    width: { size: cw * n, type: d.WidthType.DXA }, columnWidths: Array(n).fill(cw),
    rows: rows.map((r, i) => new d.TableRow({ tableHeader: i === 0, cantSplit: true, children: r.map((c) => new d.TableCell({
      width: { size: cw, type: d.WidthType.DXA }, borders: { top: bd, bottom: bd, left: bd, right: bd },
      shading: i === 0 ? { type: d.ShadingType.CLEAR, color: "auto", fill: "111111" } : undefined,
      margins: { top: 60, bottom: 60, left: 100, right: 100 },
      children: [new d.Paragraph({ spacing: { after: 0 }, children: runs(c, i === 0 ? { bold: true, color: "FFFFFF", size: 18 } : { size: 18 }) })],
    })) })),
  });
}
let inst = 0, prev = "";
const children = [];
for (const b of blocks) {
  if (b.t === "ol" && prev !== "ol" && b.n === 1) inst++; // lista nova recomeça em 1; "2." após um bloco de código continua a anterior
  prev = b.t;
  if (b.t === "table") children.push(table(b.rows), new d.Paragraph({ text: "" }));
  else if (b.t === "code") b.lines.forEach((c, k) => children.push(new d.Paragraph({ spacing: { after: k === b.lines.length - 1 ? 160 : 0 },
    shading: { type: d.ShadingType.CLEAR, color: "auto", fill: "F2F2F2" }, indent: { left: 200 },
    children: [new d.TextRun({ text: c, font: "Courier New", size: 18 })] })));
  else if (b.t === "note") children.push(new d.Paragraph({ indent: { left: 200 }, shading: { type: d.ShadingType.CLEAR, color: "auto", fill: "FFF6D6" },
    border: { left: { style: d.BorderStyle.SINGLE, size: 18, color: "E0B000", space: 6 } }, children: runs(b.s) }));
  else if (b.t === "h1") children.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, children: runs(b.s) }));
  else if (b.t === "h2") children.push(new d.Paragraph({ heading: d.HeadingLevel.HEADING_2, children: runs(b.s) }));
  else if (b.t === "ul") children.push(new d.Paragraph({ numbering: { reference: "bul", level: 0 }, children: runs(b.s) }));
  else if (b.t === "ol") children.push(new d.Paragraph({ numbering: { reference: "num", level: 0, instance: inst }, children: runs(b.s) }));
  else children.push(new d.Paragraph({ children: runs(b.s) }));
}
const doc = new d.Document({
  creator: "OSLO.", title,
  styles: {
    default: { document: { run: { font: "Arial", size: 21 }, paragraph: { spacing: { after: 120, line: 300 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Arial", size: 32, bold: true, color: "111111" }, paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: "Arial", size: 25, bold: true, color: "333333" }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bul", levels: [{ level: 0, format: d.LevelFormat.BULLET, text: "•", alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "num", levels: [{ level: 0, format: d.LevelFormat.DECIMAL, text: "%1.", alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
  ] },
  sections: [{
    properties: { page: { margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } }, titlePage: true },
    headers: { default: new d.Header({ children: [new d.Paragraph({ alignment: d.AlignmentType.RIGHT, children: [new d.TextRun({ text: title, size: 16, color: "888888" })] })] }) },
    footers: { default: new d.Footer({ children: [new d.Paragraph({ alignment: d.AlignmentType.CENTER, children: [new d.TextRun({ children: [d.PageNumber.CURRENT], size: 16, color: "888888" })] })] }) },
    children: [
      new d.Paragraph({ spacing: { before: 3600 }, children: [new d.TextRun({ text: "OSLO.", bold: true, size: 72 })] }),
      new d.Paragraph({ spacing: { before: 200, after: 200 }, border: { bottom: { style: d.BorderStyle.SINGLE, size: 12, color: "111111", space: 8 } }, children: [new d.TextRun({ text: title, size: 40 })] }),
      ...subtitle.map((s) => new d.Paragraph({ spacing: { after: 80 }, children: [new d.TextRun({ text: s, size: 22, color: "555555" })] })),
      new d.Paragraph({ children: [new d.PageBreak()] }),
      new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, children: [new d.TextRun("Sumário")] }),
      ...toc.map((s) => new d.Paragraph({ spacing: { after: 60 }, children: [new d.TextRun(s)] })),
      new d.Paragraph({ children: [new d.PageBreak()] }),
      ...children,
    ],
  }],
});

// ---------- HTML -> PDF
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const inline = (s) => split(s).map((t) => t.startsWith("**") ? `<b>${esc(t.slice(2, -2))}</b>` : t.startsWith("`") ? `<code>${esc(t.slice(1, -1))}</code>` : esc(t)).join("");
let html = "", open = "";
for (const b of blocks) {
  const tag = b.t === "ul" || b.t === "ol" ? b.t : "";
  if (open && open !== tag) { html += `</${open}>`; open = ""; }
  if (tag && !open) { html += tag === "ol" ? `<ol start="${b.n}">` : `<${tag}>`; open = tag; }
  if (tag) html += `<li>${inline(b.s)}</li>`;
  else if (b.t === "h1") html += `<h1>${inline(b.s)}</h1>`;
  else if (b.t === "h2") html += `<h2>${inline(b.s)}</h2>`;
  else if (b.t === "p") html += `<p>${inline(b.s)}</p>`;
  else if (b.t === "code") html += `<pre>${esc(b.lines.join("\n"))}</pre>`;
  else if (b.t === "note") html += `<div class="note">${inline(b.s)}</div>`;
  else html += `<table><thead><tr>${b.rows[0].map((c) => `<th>${inline(c)}</th>`).join("")}</tr></thead><tbody>${b.rows.slice(1).map((r) => `<tr>${r.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
}
if (open) html += `</${open}>`;
const page = `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>${esc(title)}</title><style>
@page{size:A4;margin:22mm 22mm 20mm}
body{font:10.5pt/1.5 Arial,Helvetica,sans-serif;color:#111}
.cover{height:240mm;display:flex;flex-direction:column;justify-content:center;page-break-after:always}
.cover .logo{font-size:44pt;font-weight:700}.cover h1{font-size:22pt;font-weight:400;border-bottom:2px solid #111;padding-bottom:8px;margin:10px 0 14px}
.cover p{color:#555;margin:2px 0}.toc{page-break-after:always}.toc li{margin:4px 0}
h1{font-size:16pt;margin:22px 0 8px;page-break-after:avoid}h2{font-size:12.5pt;color:#333;margin:16px 0 6px;page-break-after:avoid}
table{width:100%;border-collapse:collapse;margin:8px 0 14px;font-size:9pt;page-break-inside:auto}
th{background:#111;color:#fff;text-align:left}th,td{border:1px solid #bfbfbf;padding:4px 6px;vertical-align:top}tr{page-break-inside:avoid}
pre{font:8.8pt/1.45 Menlo,Consolas,monospace;background:#f2f2f2;border-left:3px solid #111;padding:8px 10px;white-space:pre-wrap;page-break-inside:avoid}
.note{background:#fff6d6;border-left:4px solid #e0b000;padding:8px 10px;margin:10px 0}
code{white-space:nowrap;font-family:Menlo,Consolas,monospace;font-size:8.5pt;background:#f2f2f2;padding:0 3px}li{margin:2px 0}
</style><body><section class="cover"><div class="logo">OSLO.</div><h1>${esc(title)}</h1>${subtitle.map((s) => `<p>${esc(s)}</p>`).join("")}</section>
<section class="toc"><h1>Sumário</h1><ol style="list-style:none;padding:0">${toc.map((s) => `<li>${esc(s)}</li>`).join("")}</ol></section>${html}</body></html>`;

d.Packer.toBuffer(doc).then((buf) => {
  const docx = path.join(DIR, OUT + ".docx");
  if (!PDF_ONLY) fs.writeFileSync(docx, buf);
  const tmp = path.join(DIR, OUT + ".tmp.html");
  fs.writeFileSync(tmp, page);
  const chrome = process.env.CHROME || ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium"].find((c) => !c.startsWith("/") || fs.existsSync(c));
  const pdf = path.join(DIR, OUT + ".pdf");
  execFileSync(chrome, ["--headless", "--disable-gpu", "--no-pdf-header-footer", `--print-to-pdf=${pdf}`, "file://" + tmp], { stdio: "ignore" });
  fs.unlinkSync(tmp);
  console.log((PDF_ONLY ? "" : docx + "\n") + pdf);
});
