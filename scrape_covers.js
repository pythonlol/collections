const puppeteer = require('puppeteer-core');
const fs = require('fs');
const path = require('path');

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const IMG_DIR = path.join(__dirname, 'images');
const TEST_MODE = process.argv.includes('--test');
const FORCE = process.argv.includes('--force');
const DELAY = 1500;

function isContentImage(url) {
  if (!url || !url.startsWith('http')) return false;
  const u = url.toLowerCase();
  // Must be from content CDN
  if (!(u.includes('douyinpic') || u.includes('byteimg') || u.includes('p-sign') || u.includes('tos-cn-p-'))) return false;
  // Must NOT be favicon/logo/icon/avatar
  if (u.includes('favicon') || u.includes('logo') || u.includes('/icon') || u.includes('avatar') || u.includes('emblem')) return false;
  return true;
}

async function scrapeCover(browser, video) {
  const page = await browser.newPage();
  try {
    await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36');
    await page.setViewport({ width: 1280, height: 720 });

    await page.goto(`https://www.douyin.com/video/${video.id}`, {
      waitUntil: 'networkidle2',
      timeout: 30000
    });

    await new Promise(r => setTimeout(r, 3000));

    // Check for CAPTCHA
    const title = await page.title();
    if (title.includes('验证') || title.includes('captcha')) {
      console.log('\n  CAPTCHA! waiting 8s...');
      await new Promise(r => setTimeout(r, 8000));
    }

    // Collect ALL candidate cover URLs from rendered DOM
    const candidates = await page.evaluate(() => {
      const result = [];
      const seen = new Set();

      function add(url, priority) {
        if (!url || !url.startsWith('http') || seen.has(url)) return;
        seen.add(url);
        result.push({ url, priority });
      }

      // 1. og:image
      const og = document.querySelector('meta[property="og:image"]');
      if (og && og.content) add(og.content, 1);

      // 2. video poster
      document.querySelectorAll('video').forEach(v => {
        if (v.poster) add(v.poster, 2);
      });

      // 3. img tags (prefer larger images)
      document.querySelectorAll('img').forEach(img => {
        const src = img.src || img.getAttribute('data-src') || '';
        const w = img.naturalWidth || img.width || 0;
        const h = img.naturalHeight || img.height || 0;
        add(src, w * h > 50000 ? 3 : 5); // large images get priority 3, small get 5
      });

      // 4. background images
      document.querySelectorAll('[style*="background-image"]').forEach(div => {
        const style = div.getAttribute('style') || '';
        const m = style.match(/url\(["']?(https?:\/\/[^"')]+)["']?\)/);
        if (m) add(m[1], 4);
      });

      return result.sort((a, b) => a.priority - b.priority);
    });

    // Filter to only content CDN images
    const validCandidates = candidates.filter(c => isContentImage(c.url));

    if (validCandidates.length === 0) {
      const html = await page.content();
      const imgCount = (html.match(/<img/g) || []).length;
      const allUrls = candidates.map(c => c.url.slice(0, 80));
      console.log(`\n  No content CDN image found. ${candidates.length} candidates, ${imgCount} imgs`);
      if (allUrls.length > 0) console.log(`  URLs: ${JSON.stringify(allUrls.slice(0, 3))}`);
      return { success: false, error: 'no_content_image' };
    }

    // Try each candidate until we get a valid image (>5KB JPEG)
    for (const candidate of validCandidates) {
      try {
        const resp = await fetch(candidate.url, {
          headers: { 'Referer': 'https://www.douyin.com/', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' }
        });
        if (!resp.ok) continue;
        const buf = Buffer.from(await resp.arrayBuffer());
        // Must be valid JPEG and > 5KB
        if (buf.length > 5000 && buf[0] === 0xFF && buf[1] === 0xD8) {
          fs.writeFileSync(path.join(IMG_DIR, `${video.id}.jpg`), buf);
          return { success: true, size: buf.length, url: candidate.url };
        }
      } catch (e) {
        // Try next candidate
      }
    }

    return { success: false, error: 'all_too_small' };

  } catch (e) {
    return { success: false, error: e.message };
  } finally {
    await page.close();
  }
}

async function main() {
  const videos = JSON.parse(fs.readFileSync(path.join(__dirname, 'videos.json'), 'utf-8'));
  const list = TEST_MODE ? videos.slice(0, 2) : videos;

  console.log(`Scraping ${list.length} video covers${TEST_MODE ? ' (TEST MODE)' : ''}...\n`);

  const browser = await puppeteer.launch({
    executablePath: EDGE,
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-blink-features=AutomationControlled', '--mute-audio']
  });

  let success = 0, failed = 0, skipped = 0;
  const errors = [];

  for (let i = 0; i < list.length; i++) {
    const v = list[i];
    const imgPath = path.join(IMG_DIR, `${v.id}.jpg`);

    // Skip if already has a valid JPEG > 5KB (allows resume)
    if (!TEST_MODE && !FORCE && fs.existsSync(imgPath)) {
      const stat = fs.statSync(imgPath);
      if (stat.size > 5000) {
        const data = fs.readFileSync(imgPath);
        if (data[0] === 0xFF && data[1] === 0xD8) {
          skipped++;
          continue;
        }
      }
    }

    process.stdout.write(`[${i + 1}/${list.length}] ${v.id} (${v.category})...`);

    const result = await scrapeCover(browser, v);
    if (result.success) {
      console.log(` OK ${(result.size / 1024).toFixed(1)}KB`);
      success++;
    } else {
      console.log(` FAIL: ${result.error}`);
      failed++;
      errors.push({ id: v.id, category: v.category, title: v.title, error: result.error });
    }

    await new Promise(r => setTimeout(r, DELAY));
  }

  await browser.close();

  console.log(`\n${'='.repeat(50)}`);
  console.log(`Success: ${success} | Skipped: ${skipped} | Failed: ${failed} | Total: ${list.length}`);
  if (failed > 0) {
    fs.writeFileSync(path.join(__dirname, 'scrape_errors.json'), JSON.stringify(errors, null, 2));
    console.log('Errors saved to scrape_errors.json');
  }
}

main().catch(console.error);
