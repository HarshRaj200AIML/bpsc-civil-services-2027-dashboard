// Parallel OCR worker pool. Reads index.json, skips images that already have .txt.
const { createWorker } = require('tesseract.js');
const fs = require('fs');
const path = require('path');

const T = 'C:/Users/harsh/AppData/Local/Temp/ocr';
const N = parseInt(process.argv[2] || '4', 10);

const index = JSON.parse(fs.readFileSync(path.join(T, 'index.json'), 'utf-8'));
const todo = index.filter((r) => !fs.existsSync(r.image.replace(/\.png$/, '.json')));
console.log('images total', index.length, 'todo', todo.length);
let cursor = 0;
let done = 0;
const t0 = Date.now();

async function run(id) {
  const worker = await createWorker(['hin', 'eng'], 1, {
    langPath: path.join(T, 'lang'),
    cachePath: path.join(T, 'langcache'),
    gzip: false,
    logger: () => {},
  });
  while (true) {
    const i = cursor++;
    if (i >= todo.length) break;
    const rec = todo[i];
    try {
      const { data } = await worker.recognize(rec.image);
      fs.writeFileSync(rec.image.replace(/\.png$/, '.json'), JSON.stringify({
        text: data.text, confidence: data.confidence,
        lines: (data.blocks || []).flatMap((b) => (b.paragraphs || []).flatMap((p) => p.lines || []))
          .map((l) => ({ text: l.text, conf: Math.round(l.confidence), bbox: l.bbox })),
      }));
    } catch (e) {
      fs.writeFileSync(rec.image.replace(/\.png$/, '.json'), JSON.stringify({ text: '', confidence: 0, error: String(e) }));
    }
    done++;
    if (done % 20 === 0) console.log('done', done, '/', todo.length, 's', Math.round((Date.now() - t0) / 1000));
  }
  await worker.terminate();
}

Promise.all(Array.from({ length: N }, (_, i) => run(i))).then(() => {
  console.log('ALL DONE', done, 'in', Math.round((Date.now() - t0) / 1000), 's');
});
