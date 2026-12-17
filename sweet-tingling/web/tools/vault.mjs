// Seals the private parts of the site so it can live on public GitHub Pages:
// every photo in web/photos/ plus content.js (letter, poems, reasons) and photos.js (captions, dates).
// The visitor types the secret word once; main.js decrypts everything in the browser.
//
//   node tools/vault.mjs "secret word"     (run from web/) -> writes web/vault/ in place. Commit web/vault/ and push:
//       .github/workflows/sweet-tingling-pages.yml publishes index.html, style.css, main.js, assets/ and vault/.
//       Locally the site keeps using the plain files; open http://localhost:8092/?vault to test the lock screen.
//   node tools/vault.mjs "secret word" --out C:\path\to\deploy-repo
//       -> alternative: a ready-to-push site in a separate repo (no plain photos, no content.js / photos.js, no tools/)
//   node tools/vault.mjs --clean           -> deletes web/vault/
//
// Format: each .bin = 12-byte IV + AES-256-GCM ciphertext (tag appended, same as WebCrypto).
// Key = PBKDF2-SHA256(secret, random salt, ITER). meta.check = the sealed text "sweet tingling",
// which main.js opens first to verify the secret word.
import { readdir, readFile, writeFile, mkdir, rm, cp } from "node:fs/promises";
import { join, dirname, resolve, relative } from "node:path";
import { fileURLToPath } from "node:url";

const WEB = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const ITER = 310000;
const MODULES = ["content", "photos"];
const SITE_FILES = ["index.html", "style.css", "main.js"];
const { subtle } = globalThis.crypto;
const b64 = (u8) => Buffer.from(u8).toString("base64");

const args = process.argv.slice(2);
const outIdx = args.indexOf("--out");
const outDir = outIdx >= 0 ? resolve(args[outIdx + 1] || "") : null;
const secret = args.find((a, i) => !a.startsWith("--") && !(outIdx >= 0 && i === outIdx + 1));

if (args.includes("--clean")) {
  await rm(join(WEB, "vault"), { recursive: true, force: true });
  console.log("removed", join(WEB, "vault"));
  process.exit(0);
}
if (!secret) {
  console.log('usage: node tools/vault.mjs "secret word" [--out DIR]   |   node tools/vault.mjs --clean');
  process.exit(1);
}
if (secret.trim().length < 6) {
  console.error("Pick a secret word of at least 6 characters (a short phrase is best).");
  process.exit(1);
}
if (outDir && !relative(WEB, outDir).startsWith("..")) {
  console.error("--out must be a folder outside web/ (for example a separate deploy repo).");
  process.exit(1);
}

const salt = crypto.getRandomValues(new Uint8Array(16));
const base = await subtle.importKey("raw", new TextEncoder().encode(secret.trim()), "PBKDF2", false, ["deriveKey"]);
const key = await subtle.deriveKey({ name: "PBKDF2", salt, iterations: ITER, hash: "SHA-256" }, base,
  { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
async function seal(bytes) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await subtle.encrypt({ name: "AES-GCM", iv }, key, bytes));
  const out = new Uint8Array(12 + ct.length); out.set(iv); out.set(ct, 12);
  return out;
}

const site = outDir || WEB;
const vault = join(site, "vault");
await rm(vault, { recursive: true, force: true });
await mkdir(vault, { recursive: true });
const photos = (await readdir(join(WEB, "photos"))).filter((f) => f.endsWith(".jpg"));
let bytes = 0;
for (const f of photos) {
  const sealed = await seal(await readFile(join(WEB, "photos", f)));
  await writeFile(join(vault, f.replace(/\.jpg$/, ".bin")), sealed);
  bytes += sealed.length;
}
for (const m of MODULES) await writeFile(join(vault, `${m}.bin`), await seal(await readFile(join(WEB, `${m}.js`))));
const check = await seal(new TextEncoder().encode("sweet tingling"));
await writeFile(join(vault, "meta.json"), JSON.stringify({ v: 2, salt: b64(salt), iter: ITER, check: b64(check), modules: MODULES }, null, 1));
console.log(`sealed ${photos.length} photos (${(bytes / 1048576).toFixed(1)} MB) + ${MODULES.map((m) => m + ".js").join(", ")} into ${vault}`);

if (outDir) {
  for (const f of SITE_FILES) await cp(join(WEB, f), join(outDir, f));
  await rm(join(outDir, "assets"), { recursive: true, force: true });
  await cp(join(WEB, "assets"), join(outDir, "assets"), { recursive: true });
  for (const f of ["content.js", "photos.js", "photos", "tools"]) await rm(join(outDir, f), { recursive: true, force: true });
  console.log(`deploy folder ready: ${outDir}  (push it; GitHub Pages serves it as is)`);
} else {
  console.log("Next: commit sweet-tingling/web/vault/ and push to main; the Pages workflow deploys it.");
  console.log("Test the lock screen locally at http://localhost:8092/?vault");
}
