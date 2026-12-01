import fs from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const submission = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const modules = process.env.RUNTIME_NODE_MODULES || path.join(submission, '.build/node_modules');
const artifactTool = path.join(modules, '@oai/artifact-tool/dist/artifact_tool.mjs');
const { FileBlob, PresentationFile } = await import(pathToFileURL(artifactTool).href);
const file = process.argv[2] ? path.resolve(process.argv[2]) : path.join(submission, 'deliverables/Defense_Presentation.pptx');
const output = process.argv[3] ? path.resolve(process.argv[3]) : path.join(submission, 'deliverables/previews/defense');
const deck = await PresentationFile.importPptx(await FileBlob.load(file));
const pages = deck.slides.items.length;
if (!pages) throw new Error('The presentation has no slides.');
await fs.mkdir(output, { recursive: true });
for (const [index, slide] of deck.slides.items.entries()) {
  const image = await deck.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(output, `${index + 1}.png`), new Uint8Array(await image.arrayBuffer()));
}
const sha256 = createHash('sha256').update(await fs.readFile(file)).digest('hex');
await fs.writeFile(path.join(output, 'manifest.json'), JSON.stringify({ pages, sha256 }, null, 2) + '\n');
console.log(`Prepared ${pages} slide previews.`);
