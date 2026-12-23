// Text preparation for Markdown with math: every LaTeX notation models and users write becomes the $ / $$ form
// remark-math understands, outside code. Currency ("$5 and $10") stays text.

const CODE = /(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]+`)/g;
const ENVS = "equation|align|gather|multline|eqnarray|split|cases|matrix|pmatrix|bmatrix|vmatrix|Bmatrix|Vmatrix|array|aligned|gathered|alignat";
// what already has its dollars: $$ ... $$, a $$ still being written, $ ... \begin ... $ on one line
const FORMULA = /(\$\$[\s\S]+?\$\$|\$\$[\s\S]*$|\$[^$\n]*\\begin\{[^$\n]*\$)/;
const BARE_ENV = new RegExp(`\\\\begin\\{(${ENVS})\\*?\\}[\\s\\S]+?\\\\end\\{\\1\\*?\\}`, "g");

function mathPart(s) {
  // "$...$" / "$$...$$" written as an example of the notation (only dots inside): text, not a formula
  s = s.replace(/\$\$([ \t]*(?:\.{2,}|…)[ \t]*)\$\$/g, (_, m) => `\\$\\$${m}\\$\\$`)
    .replace(/(^|[^\\$])\$([ \t]*(?:\.{2,}|…)[ \t]*)\$(?!\$)/g, (_, pre, m) => `${pre}\\$${m}\\$`);
  // \[ ... \]  ->  $$ ... $$     \( ... \)  ->  $ ... $
  s = s.replace(/\\\[([\s\S]+?)\\\]/g, (_, m) => `\n$$\n${m.trim()}\n$$\n`);
  s = s.replace(/\\\(([\s\S]+?)\\\)/g, (_, m) => `$${m.trim()}$`);
  // a bare \begin{align}...\end{align} block; one inside a formula ("$$f(x) = \begin{cases}...$$") stays as it is
  s = s.split(FORMULA).map((part, i) => (i % 2 ? part : part.replace(BARE_ENV, (env) => `\n$$\n${env}\n$$\n`))).join("");
  // $$ ... $$ written inline in a sentence, or with TeX on the same line as its dollars: display math on its own lines
  // (remark-math takes "$$x" for an opening line and swallows the rest). Pairs are taken left to right; an empty line
  // inside means these two dollars are not a pair.
  s = s.replace(/\$\$([\s\S]+?)\$\$/g, (all, m, off, whole) => {
    if (/^[ \t]*\n[\s\S]*\n[ \t]*$/.test(m) || /\n[ \t]*\n/.test(m)) return all; // already on its own lines
    const before = whole.slice(Math.max(0, off - 1), off);
    const after = whole.slice(off + all.length, off + all.length + 1);
    return `${before && before !== "\n" ? "\n" : ""}$$\n${m.trim()}\n$$${after && after !== "\n" ? "\n" : ""}`;
  });
  // currency: "$5 and $10", "$1,200 per month" -> escaped dollars (math has operators, commands or letters glued)
  s = s.replace(/(^|[^\\$])\$(\d[\d.,]*)(?=[\s,.;:!?)]|$)/gm, (m, pre, num) => `${pre}\\$${num}`);
  return s;
}

export function prepareMath(text) {
  if (!text || !/[$\\]/.test(text)) return text;
  return text.split(CODE).map((part, i) => (i % 2 ? part : mathPart(part))).join("");
}

// A user's message keeps its line breaks (Markdown would join single lines into one paragraph).
export function keepBreaks(text) {
  return text.split(CODE).map((part, i) => (i % 2 ? part
    : part.replace(/([^\n])\n(?=[^\n])/g, (m, ch, off, all) => {
      // not inside a list/table/heading structure line pair, where Markdown already breaks
      const next = all.slice(off + 2, off + 6);
      return /^(\s*[-*+]\s|\s*\d+[.)]\s|\s*\||\s*#|\s*>)/.test(next) ? m : `${ch}  \n`;
    }))).join("");
}
