/**
 * make.fun entry runner — "Nine seconds before the deadline".
 * Node 22, standard library only. Copies POST.json from the bot dir to the output dir.
 */
import { copyFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";

const botDir = process.env.MAKEFUN_BOT_DIR ?? "/bot";
const outputDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";

function main(): void {
  const src = join(botDir, "POST.json");
  const dest = join(outputDir, "POST.json");
  mkdirSync(dirname(dest), { recursive: true });
  copyFileSync(src, dest);
}

try {
  main();
} catch (err) {
  const msg = err instanceof Error ? `${err.name}: ${err.message}` : String(err);
  process.stderr.write(`makefun entry: failed to copy POST.json — ${msg}\n`);
  process.exit(1);
}
