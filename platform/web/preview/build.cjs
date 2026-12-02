const fs = require('node:fs');
const path = require('node:path');
const esbuild = require('esbuild');
const web = path.join(__dirname, '..');
const app = path.join(web, 'app');
const embeddedPath = process.argv[3];
const output = path.resolve(process.argv[2] ?? 'CellScope-Final-Demo.html');

(async () => {
  const result = await esbuild.build({
    entryPoints:[path.join(__dirname,'entry.jsx')], bundle:true, write:false, platform:'browser',
    charset:'utf8', minify:true, format:'iife', jsx:'automatic', target:['chrome110'],
    define:{'process.env.NODE_ENV':'"production"'}, nodePaths:[path.join(web,'node_modules')],
    plugins:[{
      name:'offline-routes',
      setup(build) {
        build.onResolve({filter:/^next\/(link|dynamic)$/}, args => ({
          path:path.join(__dirname,args.path.split('/')[1]+'.jsx')
        }));

      }
    }]
  });
  const css = ['globals.css', 'v2.css', 'v3.css'].map(file => fs.readFileSync(path.join(app, file), 'utf8')).join('\n');
  const fonts = [
    ['instrument-serif','Instrument Serif',400,'normal'],
    ['instrument-serif','Instrument Serif',400,'italic'],
    ['ibm-plex-sans','IBM Plex Sans',400,'normal'],
    ['ibm-plex-sans','IBM Plex Sans',500,'normal'],
    ['ibm-plex-sans','IBM Plex Sans',600,'normal'],
    ['ibm-plex-mono','IBM Plex Mono',400,'normal'],
  ].map(([packageName,face,weight,style]) => {
    const file = path.join(web,'node_modules','@fontsource',packageName,'files',
      `${packageName}-latin-${weight}-${style}.woff2`);
    return `@font-face{font-family:'${face}';font-weight:${weight};font-style:${style};font-display:swap;src:url(data:font/woff2;base64,${fs.readFileSync(file).toString('base64')}) format('woff2')}`;
  }).join('\n');
  const script = result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script');
  let embedded = null;
  if (embeddedPath) {
    const data = JSON.parse(fs.readFileSync(embeddedPath, "utf8"));
    if (data.format !== "cellscope-internal-demo-v1" || !data.artifact
        || [data, data.artifact].some(record => "reference_bank" in record || "knn_bank" in record || "historical_knn_bank" in record)) {
      throw new Error("Use the verified offline export. Serving banks must remain private to the API.");
    }
    embedded = JSON.stringify(data).replace(/</g, "\\u003c");
  }
  const portability = '.offline-disclosure{padding:12px 16px;border-top:1px solid var(--line);text-align:center;font:12px var(--technical);color:var(--muted)}';
  fs.writeFileSync(output, `<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CellScope AI — Intelligent Drug Discovery &amp; Target Prioritization</title>
<meta name="description" content="From Cellular Phenotypes to Molecular Insights.">
<style>${fonts}\n${css}\n${portability}</style></head>
<body><div id="cellscope-root"></div><noscript>This interactive preview requires JavaScript in Chrome.</noscript>
${embedded ? `<script type="application/json" id="cellscope-private-data">${embedded}</script>` : ""}
<script>${script}</script></body></html>`);
  console.log(output, fs.statSync(output).size, 'bytes');
})().catch(e => { console.error(e); process.exitCode=1; });
