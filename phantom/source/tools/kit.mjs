// Where the Teardown kit and Chrome are. Set TEARDOWN_KIT or CHROMIUM to use other places.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const kit = [process.env.TEARDOWN_KIT, path.join(ROOT, '../teardown-kit'), path.join(ROOT, '../.claude/skills/teardown')].find(d => d && fs.existsSync(path.join(d, 'node_modules')));
if (!kit) { console.error('Teardown kit not found. Put it in ../teardown-kit and run "npm install" there, or set TEARDOWN_KIT.'); process.exit(1); }
export const LIB = path.join(kit, 'node_modules').replaceAll('\\', '/');
const own = path.join(process.env.LOCALAPPDATA ?? '', 'ms-playwright/chromium-1248/chrome-win64/chrome.exe');
export const CHROME = process.env.CHROMIUM || (fs.existsSync(own) ? own : undefined);     // undefined: the browser Playwright installed
export const GPU = process.platform === 'win32' ? ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu'] : ['--ignore-gpu-blocklist', '--enable-gpu'];
