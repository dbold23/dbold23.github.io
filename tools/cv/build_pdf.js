// Render tools/cv/cv.html to assets/Sambold_Daniel_CV.pdf. Needs Playwright: node tools/cv/build_pdf.js
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.join(__dirname, 'cv.html'));
  await page.pdf({ path: path.join(__dirname, '../../assets/Sambold_Daniel_CV.pdf'), preferCSSPageSize: true });
  await browser.close();
})();
