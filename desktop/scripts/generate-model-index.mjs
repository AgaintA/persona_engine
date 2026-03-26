import { readdir, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';

const ROOT = process.cwd();
const modelsDir = path.join(ROOT, 'public', 'models');
const outputFile = path.join(modelsDir, 'index.json');

async function walk(dir) {
  const entries = await readdir(dir, { withFileTypes: true });
  const files = [];

  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await walk(full)));
      continue;
    }

    if (entry.isFile() && entry.name.endsWith('.model3.json')) {
      files.push(full);
    }
  }

  return files;
}

function toUrl(filePath) {
  const rel = path.relative(path.join(ROOT, 'public'), filePath).replaceAll('\\', '/');
  return `/${rel}`;
}

function toLabel(filePath) {
  const parentDir = path.basename(path.dirname(filePath));
  if (parentDir === 'runtime') {
    return path.basename(path.dirname(path.dirname(filePath)));
  }

  return path.basename(filePath).replace('.model3.json', '');
}

async function findReadme(filePath) {
  const dir = path.dirname(filePath);
  const candidates = [
    path.join(dir, 'ReadMe.txt'),
    path.join(dir, 'README.md'),
    path.join(dir, 'README.txt'),
    path.join(path.dirname(dir), 'ReadMe.txt'),
    path.join(path.dirname(dir), 'README.md'),
    path.join(path.dirname(dir), 'README.txt'),
  ];

  for (const candidate of candidates) {
    const exists = await stat(candidate).then(() => true).catch(() => false);
    if (exists) {
      return toUrl(candidate);
    }
  }

  return '';
}

async function main() {
  const exists = await stat(modelsDir).then(() => true).catch(() => false);
  if (!exists) {
    throw new Error(`models directory not found: ${modelsDir}`);
  }

  const files = await walk(modelsDir);
  const models = [];
  for (const filePath of files.sort((a, b) => a.localeCompare(b))) {
    models.push({
      url: toUrl(filePath),
      label: toLabel(filePath),
      readme: await findReadme(filePath),
    });
  }

  await writeFile(outputFile, `${JSON.stringify({ models }, null, 2)}\n`, 'utf8');
  console.log(`Generated ${outputFile} with ${models.length} model(s).`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
