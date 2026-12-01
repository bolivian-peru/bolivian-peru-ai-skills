// Renders the repo and per-skill social preview images (1280x640) from template.html with headless Chrome.
// Usage: node assets/og/build.mjs  (SKIP_IMAGES=1 rebuilds only docs/ from the existing PNGs)   (run from the repo root; set CHROME to override the browser path)
import { readFileSync, writeFileSync, mkdtempSync, copyFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const template = readFileSync('assets/og/template.html', 'utf8');
const skills = JSON.parse(readFileSync('assets/og/skills.json', 'utf8'));
const work = mkdtempSync(join(tmpdir(), 'og-'));

for (const s of skills) {
  if (process.env.SKIP_IMAGES) break;
  const html = template
    .replace('{{kicker}}', s.kicker).replace('{{title}}', s.title).replace('{{sub}}', s.sub)
    .replace('{{chips}}', s.chips.map(c => `<span class="chip">${c}</span>`).join(''))
    .replace('{{path}}', s.slug ? `/${s.slug}` : '');
  const page = join(work, `${s.slug || 'repo'}.html`);
  writeFileSync(page, html);
  const out = s.out || `${s.slug}/assets/og.png`;
  execFileSync('mkdir', ['-p', out.slice(0, out.lastIndexOf('/'))]);
  execFileSync(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--virtual-time-budget=4000',
    '--window-size=1280,640', `--screenshot=${join(process.cwd(), out)}`, `file://${page}`], { stdio: 'ignore' });
  console.log(out);
}

// Share pages for GitHub Pages (docs/): GitHub folder links always show the repo-wide preview, so each skill gets
// its own small page whose og:image is that skill's card. Images are served from the repo via raw.githubusercontent.com.
const REPO = 'https://github.com/bolivian-peru/bolivian-peru-ai-skills';
const SITE = 'https://bolivian-peru.github.io/bolivian-peru-ai-skills';
const text = html => html.replace(/<br\/>/g, ' ').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&');
const esc = value => value.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
const imgPath = s => s.out || `${s.slug}/assets/og.png`;
const pageImg = s => (s.slug ? `${s.slug}/og.png` : 'social-preview.png');
const page = (s, links) => {
  const name = text(s.title);
  const title = s.seoTitle || (s.slug ? `${name} · bolivian-peru AI skills` : 'bolivian-peru AI skills');
  const desc = text(s.sub);
  const img = `${SITE}/${pageImg(s)}`, alt = `${name}: ${desc}`;
  const url = `${SITE}/${s.slug ? `${s.slug}/` : ''}`, repo = s.slug ? `${REPO}/tree/main/${s.slug}` : REPO;
  const h1 = s.h1 || (s.slug ? `${name}: an AI agent skill` : 'bolivian-peru AI skills: free, production-grade skills for Claude, Cursor and any agent');
  const points = s.points ? `<h2>What it does</h2><ul>${s.points.map(p => `<li>${esc(p)}</li>`).join('')}</ul>` : '';
  const steps = s.steps ? `<h2>How it works</h2><ol>${s.steps.map(p => `<li>${esc(p)}</li>`).join('')}</ol>` : '';
  const install = s.install ? `<h2>Use it</h2><pre><code>${esc(s.install)}</code></pre>` : '';
  const faq = s.faq ? `<h2>Questions</h2>${s.faq.map(f => `<h3>${esc(f.q)}</h3><p>${esc(f.a)}</p>`).join('')}` : '';
  const extra = [
    s.slug && { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'bolivian-peru AI skills', item: `${SITE}/` },
      { '@type': 'ListItem', position: 2, name, item: url }] },
    s.faq && { '@context': 'https://schema.org', '@type': 'FAQPage', mainEntity: s.faq.map(f => (
      { '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })) },
  ].filter(Boolean).map(x => `<script type="application/ld+json">${JSON.stringify(x)}</script>`).join('');
  const ld = s.slug ? {
    '@context': 'https://schema.org', '@type': 'SoftwareSourceCode', name, description: desc, url,
    codeRepository: repo, license: 'https://opensource.org/license/mit', isAccessibleForFree: true,
    author: { '@type': 'Person', name: 'bolivian-peru', url: 'https://github.com/bolivian-peru' },
    keywords: (s.keywords || []).join(', ') || undefined, image: img,
  } : {
    '@context': 'https://schema.org', '@type': 'WebSite', name: 'bolivian-peru AI skills', url, description: desc,
  };
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(title)}</title><meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${url}"><meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#05070d">${s.keywords ? `<meta name="keywords" content="${esc(s.keywords.join(', '))}">` : ''}
<meta property="og:type" content="website"><meta property="og:site_name" content="bolivian-peru AI skills"><meta property="og:locale" content="en_US"><meta property="og:url" content="${url}">
<meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(desc)}">
<meta property="og:image" content="${img}"><meta property="og:image:secure_url" content="${img}"><meta property="og:image:type" content="image/png"><meta property="og:image:width" content="1280"><meta property="og:image:height" content="640"><meta property="og:image:alt" content="${esc(alt)}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(desc)}"><meta name="twitter:image" content="${img}"><meta name="twitter:image:alt" content="${esc(alt)}">
<script type="application/ld+json">${JSON.stringify(ld)}</script>${extra}
<style>body{margin:0;background:#05070d;color:#c5d2e6;font:16px/1.6 ui-monospace,Menlo,monospace;padding:32px max(16px,env(safe-area-inset-left))}
main{max-width:860px;margin:0 auto}img{width:100%;height:auto;border-radius:10px;border:1px solid #1c2638}a{color:#39c5cf}h1{font-size:1.5rem;line-height:1.25;color:#f1f5fb}h2{font-size:1.1rem;color:#f1f5fb}
.btn{display:inline-block;margin:20px 12px 0 0;padding:10px 18px;border:1px solid #39c5cf;border-radius:8px;text-decoration:none}
ul,ol{padding-left:1.2em}h3{font-size:1rem;color:#f1f5fb;margin:1.2em 0 .2em}pre{overflow:auto;background:#0b111c;border:1px solid #1c2638;border-radius:8px;padding:12px}</style></head>
<body><main><h1>${esc(h1)}</h1><img src="${img}" width="1280" height="640" alt="${esc(alt)}"><p>${esc(desc)}</p>${points}${steps}${install}${faq}
<a class="btn" href="${repo}">Open on GitHub</a>${s.slug ? `<a class="btn" href="${repo}/SKILL.md">Read SKILL.md</a>` : ''}
${links}</main></body></html>
`;
};
const list = `<h2>Skills</h2><ul>${skills.filter(s => s.slug).map(s => `<li><a href="${SITE}/${s.slug}/">${text(s.title)}</a>: ${esc(text(s.sub))}</li>`).join('')}</ul>`;
const today = new Date().toISOString().slice(0, 10);
for (const s of skills) {
  const dir = s.slug ? `docs/${s.slug}` : 'docs';
  execFileSync('mkdir', ['-p', dir]);
  writeFileSync(`${dir}/index.html`, page(s, s.slug ? '' : list));
  // The share image is served from the Pages domain itself, next to the page that names it.
  copyFileSync(imgPath(s), `docs/${pageImg(s)}`);
  console.log(`${dir}/index.html`);
}
writeFileSync('docs/.nojekyll', '');
writeFileSync('docs/robots.txt', `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`);
writeFileSync('docs/sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${skills.map(s => `  <url><loc>${SITE}/${s.slug ? `${s.slug}/` : ''}</loc><lastmod>${today}</lastmod></url>`).join('\n')}\n</urlset>\n`);
