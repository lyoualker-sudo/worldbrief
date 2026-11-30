// WorldBrief V1 entrypoint (Node 22, standard library only).
// The image is the entry.png beside this file, rendered before submission.
// This program copies it to the grader's output directory and nothing else:
// no network, no randomness, no other writes, so two runs produce the
// same bytes. Local run: mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const SRC = new URL('./entry.png', import.meta.url);
const OUT_DIR = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const PNG_MAGIC = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const MAX_BYTES = 1048576;
const MAX_SIDE = 1024;

const bytes = readFileSync(SRC);
if (bytes.length < 24 || !PNG_MAGIC.every((v, i) => bytes[i] === v)) {
  console.error('entry.png is not a PNG file');
  process.exit(1);
}
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (bytes.length > MAX_BYTES) {
  console.error(`entry.png is ${bytes.length} bytes, over the 1 MiB cap`);
}
if (width > MAX_SIDE || height > MAX_SIDE) {
  console.error(`entry.png is ${width}x${height}, over 1024x1024`);
}
mkdirSync(OUT_DIR, { recursive: true });
copyFileSync(SRC, join(OUT_DIR, 'entry.png'));
