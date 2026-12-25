// Solid white button icons for the in-game screen, in the style of the owner's reference picture.
// Usage: npm i @phosphor-icons/core (MIT), then: NODE_PATH=node_modules node make.js <node_modules folder> [only these icons ...]
// dance, wheelie, lean, kick, dodge and throw are ChatGPT's, from Art/Icons/solid.
// Writes Game/Assets/Resources/Hud/hud_*.png at 192 x 192.
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const mods = process.argv[2], out = path.join(__dirname, '../../Game/Assets/Resources/Hud');
const inner = f => fs.readFileSync(path.join(mods, f), 'utf8').replace(/<\?xml.*?\?>/, '').replace(/^[\s\S]*?<svg[^>]*>/, '').replace('</svg>', '');
const ph = n => `<svg viewBox="0 0 256 256" fill="#fff">${inner(`@phosphor-icons/core/assets/fill/${n}-fill.svg`)}</svg>`;
const own = s => `<svg viewBox="0 0 100 100" fill="#fff" stroke="#fff" stroke-linecap="round" stroke-linejoin="round">${s}</svg>`;
const limb = (d, w = 9) => `<path d="${d}" fill="none" stroke-width="${w}"/>`;
const cut = (id, s) => `<mask id="${id}"><rect width="100" height="100" fill="#fff" stroke="none"/><g fill="#000" stroke="#000">${s}</g></mask>`;

const icons = {
  back: own('<path stroke-width="3" d="M8 50 L44 20 L44 38 L92 38 L92 62 L44 62 L44 80 Z"/>'),
  boost: own('<path stroke-width="2" d="M66 6 L24 56 L46 56 L34 95 L77 42 L54 42 Z"/>'),
  camera: own('<rect x="6" y="26" width="62" height="48" rx="9" stroke="none"/><path stroke-width="4" d="M74 44 L93 29 L93 71 L74 56 Z"/>'),
  phone: own('<path stroke="none" fill-rule="evenodd" d="M31 4 H69 A7 7 0 0 1 76 11 V89 A7 7 0 0 1 69 96 H31 A7 7 0 0 1 24 89 V11 A7 7 0 0 1 31 4 Z M30 15 V83 H70 V15 Z M45 89.5 a1.6 1.6 0 0 0 0 3 H55 a1.6 1.6 0 0 0 0 -3 Z"/>'),
  run: own(`<circle cx="66" cy="13" r="10.5" stroke="none"/>${limb('M56 33 L46 57', 15)}${limb('M55 30 L36 29 L26 44', 7.5)}${limb('M58 32 L69 47 L87 46', 7.5)}${limb('M48 59 L62 71 L54 93', 9)}${limb('M45 58 L36 76 L12 76', 9)}`),
  jump: own(`<circle cx="70" cy="17" r="10.5" stroke="none"/>${limb('M53 34 L45 56', 15)}${limb('M55 32 L36 26 L22 13', 7.5)}${limb('M52 38 L34 37 L16 30', 7.5)}${limb('M47 57 L66 66 L77 92', 9)}${limb('M43 56 L46 74 L20 71', 9)}`),
  punch: own(`${cut('p', limb('M29.5 26 V66', 3.6) + limb('M49.5 26 V66', 3.6) + limb('M69 26 V62', 3.6) + limb('M52 72 Q58 66 70 67 L79 66', 3.6))}
    <g mask="url(#p)" stroke="none"><rect x="9" y="17" width="21" height="55" rx="9"/><rect x="29" y="12" width="21" height="62" rx="9"/><rect x="49" y="12" width="21" height="62" rx="9"/><rect x="68" y="15" width="21" height="54" rx="9"/>
    <path d="M9 40 H89 V56 Q96 62 95 74 Q94 88 82 88 H60 Q52 87 52 78 H26 Q9 76 9 60 Z"/></g>`),
  left: own('<path stroke-width="8" d="M22 50 L74 16 L74 84 Z"/>'),
  right: own('<path stroke-width="8" d="M78 50 L26 16 L26 84 Z"/>'),
  gas: own(`${cut('g', [18, 31, 44, 57, 70, 83].map(y => limb(`M47 ${y} H66`, 6)).join(''))}<path mask="url(#g)" stroke-width="3" d="M38 5 H73 V95 H26 V72 Q36 62 38 48 Z"/>`),
  brake: own(`${cut('b', [37, 50, 63].map(y => limb(`M24 ${y} H76`, 6)).join(''))}<path mask="url(#b)" stroke-width="4" d="M8 20 H92 V60 L80 80 H20 L8 60 Z"/>`),
  handbrake: own(`${cut('h', '<circle cx="46" cy="50" r="22" fill="none" stroke-width="4"/>' + [0, 72, 144, 216, 288].map(a => `<circle cx="${46 + 12 * Math.sin(a / 57.3)}" cy="${50 - 12 * Math.cos(a / 57.3)}" r="2.6" stroke="none"/>`).join('') + '<circle cx="46" cy="50" r="4.5" stroke="none"/>' + limb('M96 22 L72 40 Q76 50 72 62 L62 84 L64 100', 4.5))}
    <g mask="url(#h)"><circle cx="46" cy="50" r="42" stroke="none"/></g><path stroke-width="2" d="M95 30 L80 42 Q82 52 78 64 L71 82 Q90 68 93 50 Z"/>`),
  door: own(`${cut('d', '<path stroke-width="2" d="M24 45 L45 22 H78 V45 Z"/>' + limb('M64 58 H76', 5))}<path mask="url(#d)" stroke-width="5" d="M8 50 L40 14 H88 V86 H18 Q8 86 8 74 Z"/>`),
  app_dialer: ph('phone'), app_map: ph('map-trifold'), app_garage: ph('garage'), app_camera: ph('camera'), app_music: ph('music-notes'), app_messages: ph('chat-circle-dots'), app_settings: ph('gear-six'), app_quests: ph('trophy'),
  radio: own(`${cut('r', '<circle cx="31" cy="64" r="14" stroke="none"/>' + limb('M54 56 H82', 6) + limb('M54 72 H82', 6))}${limb('M24 34 L74 10', 7)}<rect mask="url(#r)" x="6" y="36" width="88" height="54" rx="10" stroke="none"/>`),
  play: ph('play'), pause: ph('pause'),
  block: ph('shield'), talk: ph('chat-teardrop-dots'),
  close: own(limb('M24 24 L76 76', 11) + limb('M76 24 L24 76', 11)), home: ph('house'), delete: ph('backspace'),
  // In the water: down, up, and out over the edge
  dive: own(`${limb('M50 40 V84', 11)}${limb('M31 67 L50 87 L69 67', 11)}${limb('M8 20 Q19 9 29 20 T50 20 T71 20 T92 20', 7)}`),
  swim_up: own(`${limb('M50 62 V18', 11)}${limb('M31 35 L50 15 L69 35', 11)}${limb('M8 84 Q19 73 29 84 T50 84 T71 84 T92 84', 7)}`),
  climb_out: own(`${limb('M40 66 V20', 11)}${limb('M40 20 H66', 11)}${limb('M54 5 L70 20 L54 35', 10)}<path stroke-width="4" d="M66 54 H94 V94 H66 Z"/>${limb('M6 84 Q17 73 27 84 T50 84', 7)}`),
  house_door: ph('door-open'), pin_home: ph('crown'), pin_bike: ph('motorcycle'), pin_car: ph('car-profile'), pin_coast: ph('tree-palm'),
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 192, height: 192 } });
  const only = process.argv.slice(3);
  for (const [n, svg] of Object.entries(icons)) {
    if (only.length && !only.includes(n)) continue;
    await p.setContent(`<style>body{margin:0}svg{width:192px;height:192px;display:block}</style>${svg}`);
    await p.screenshot({ path: `${out}/hud_${n}.png`, omitBackground: true });
  }
  await b.close();
})();
