'use strict';
const fs = require('fs');

function topWords(text, n) {
  const counts = new Map();
  for (const m of String(text).matchAll(/[\p{L}\p{N}]+/gu)) {
    const w = m[0].toLocaleLowerCase('tr');
    counts.set(w, (counts.get(w) || 0) + 1);
  }
  return [...counts.entries()]
    .sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0))
    .slice(0, n);
}

module.exports = { topWords };

if (require.main === module) {
  const args = process.argv.slice(2);
  const i = args.indexOf('--top');
  const top = i >= 0 ? Number(args[i + 1]) : 10;
  const file = args.find((a, k) => i < 0 || (k !== i && k !== i + 1));
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch (e) {
    process.stderr.write(`cannot read ${file}: ${e.message}\n`);
    process.exit(1);
  }
  for (const [w, c] of topWords(text, top)) process.stdout.write(`${w}\t${c}\n`);
}
