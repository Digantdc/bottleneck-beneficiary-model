// Evaluate an expression in the TradingView chart page over CDP and print the string result.
// Usage: node tv_eval.cjs '<js expression returning a string>' > out.json
const CDP = require(require('path').join(__dirname, '../../../../tradingview-mcp/node_modules/chrome-remote-interface'));
(async () => {
  const targets = await CDP.List({port: 9222});
  const t = targets.find(x => x.type === 'page' && x.url.startsWith('https://www.tradingview.com/chart'));
  const c = await CDP({port: 9222, target: t});
  const r = await c.Runtime.evaluate({expression: process.argv[2], awaitPromise: true, returnByValue: true});
  process.stdout.write(String(r.result.value));
  await c.close();
})().catch(e => { console.error(e.message); process.exit(1); });
