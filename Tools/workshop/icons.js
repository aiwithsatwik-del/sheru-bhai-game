// The two buttons of the workshop, in the style of Tools/hud_icons. Usage: node Tools/workshop/icons.js (needs playwright)
const path = require('path'), { chromium } = require('playwright');
const out = path.join(__dirname, '../../Game/Assets/Resources/Hud');
const svg = s => `<svg viewBox="0 0 100 100" fill="#fff" stroke="#fff" stroke-linecap="round" stroke-linejoin="round">${s}</svg>`;
const wave = d => `<path d="${d}" fill="none" stroke-width="7"/>`;
const icons = {
  horn: svg(`<path stroke-width="4" d="M8 40 H24 L56 18 V82 L24 60 H8 Z"/>${wave('M69 36 Q76 50 69 64')}${wave('M82 24 Q96 50 82 76')}`),
  // A spray gun
  workshop: svg(`<rect x="24" y="24" width="48" height="19" rx="5" stroke="none"/><rect x="36" y="8" width="24" height="13" rx="4" stroke="none"/><path stroke-width="4" d="M56 45 H70 L78 88 H60 Z"/>
    ${wave('M50 47 Q46 60 57 62')}<circle cx="12" cy="33" r="4.5" stroke="none"/><circle cx="8" cy="18" r="3.5" stroke="none"/><circle cx="8" cy="48" r="3.5" stroke="none"/>`),
};
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 192, height: 192 } });
  for (const [name, s] of Object.entries(icons)) {
    await page.setContent(`<style>body{margin:0;background:transparent}svg{width:192px;height:192px;display:block}</style>${s}`);
    await page.screenshot({ path: path.join(out, `hud_${name}.png`), omitBackground: true });
  }
  await browser.close();
})();
