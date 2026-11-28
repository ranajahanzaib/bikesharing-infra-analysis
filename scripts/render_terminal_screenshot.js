const { chromium } = require("../apps/web/node_modules/@playwright/test");
const path = require("path");
const fs = require("fs");

async function main() {
  const screenshotsDir = path.resolve(__dirname, "../docs/screenshots");
  if (!fs.existsSync(screenshotsDir)) {
    fs.mkdirSync(screenshotsDir, { recursive: true });
  }

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1200, height: 800 },
    deviceScaleFactor: 2,
    colorScheme: "dark",
  });

  const page = await context.newPage();

  const htmlContent = `
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: #090a0f;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 32px;
    min-height: 100vh;
  }
  .window {
    width: 100%;
    max-width: 1100px;
    background: #11131a;
    border: 1px solid #252836;
    border-radius: 12px;
    box-shadow: 0 24px 60px rgba(0,0,0,0.6);
    overflow: hidden;
  }
  .titlebar {
    background: #161922;
    padding: 12px 16px;
    display: flex;
    align-items: center;
    border-bottom: 1px solid #232733;
  }
  .dots {
    display: flex;
    gap: 8px;
  }
  .dot {
    width: 12px;
    height: 12px;
    border-radius: 50%;
  }
  .dot-red { background: #ff5f56; }
  .dot-yellow { background: #ffbd2e; }
  .dot-green { background: #27c93f; }
  .title {
    flex: 1;
    text-align: center;
    color: #8b92a5;
    font-size: 13px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-weight: 500;
  }
  .terminal-body {
    padding: 20px 24px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 13px;
    line-height: 1.6;
    color: #e2e8f0;
  }
  .command-block {
    margin-bottom: 22px;
  }
  .prompt {
    color: #10b981;
    font-weight: 600;
  }
  .path {
    color: #60a5fa;
  }
  .cmd {
    color: #f1f5f9;
    font-weight: 500;
  }
  .output {
    margin-top: 6px;
    color: #94a3b8;
    background: #0c0e14;
    padding: 12px 16px;
    border-radius: 8px;
    border: 1px solid #1e2230;
    overflow-x: auto;
  }
  .key { color: #38bdf8; }
  .string { color: #a3e635; }
  .number { color: #fb923c; }
  .boolean { color: #c084fc; }
  .comment { color: #64748b; font-style: italic; }
</style>
</head>
<body>
<div class="window">
  <div class="titlebar">
    <div class="dots">
      <div class="dot dot-red"></div>
      <div class="dot dot-yellow"></div>
      <div class="dot dot-green"></div>
    </div>
    <div class="title">veloatlas — engines & data pipelines (bash)</div>
  </div>
  <div class="terminal-body">
    <div class="command-block">
      <div>
        <span class="prompt">veloatlas</span>:<span class="path">~/repo</span>$ <span class="cmd">./engines/network-analyzer/target/release/veloatlas-network-analyzer data/fixtures/network-example.json</span>
      </div>
      <pre class="output">{
  <span class="key">"source_snapshot"</span>: <span class="string">"synthetic-demo-network-v1"</span>,
  <span class="key">"analysis_version"</span>: <span class="string">"1.0"</span>,
  <span class="key">"evidence_quality"</span>: <span class="string">"derived_topology"</span>,
  <span class="key">"component_count"</span>: <span class="number">2</span>,
  <span class="key">"components"</span>: [
    { <span class="key">"id"</span>: <span class="number">0</span>, <span class="key">"node_count"</span>: <span class="number">4</span>, <span class="key">"nodes"</span>: [<span class="string">"D-01"</span>, <span class="string">"D-02"</span>, <span class="string">"D-03"</span>, <span class="string">"D-05"</span>] },
    { <span class="key">"id"</span>: <span class="number">1</span>, <span class="key">"node_count"</span>: <span class="number">1</span>, <span class="key">"nodes"</span>: [<span class="string">"D-04"</span>] }
  ],
  <span class="key">"warnings"</span>: [
    <span class="string">"Connected components describe graph topology, not route convenience or safety."</span>,
    <span class="string">"Provide a versioned source snapshot; this tool does not acquire or classify infrastructure."</span>
  ]
}</pre>
    </div>

    <div class="command-block">
      <div>
        <span class="prompt">veloatlas</span>:<span class="path">~/repo</span>$ <span class="cmd">python3 pipelines/acquisition/inspect_sources.py data/fixtures/source-inspection-example.csv --dataset-name synthetic-schema-example</span>
      </div>
      <pre class="output">{
  <span class="key">"manifest_version"</span>: <span class="number">1</span>,
  <span class="key">"inspection_scope"</span>: <span class="string">"local source schema and file integrity only; no normalization or research analysis"</span>,
  <span class="key">"datasets"</span>: [{
    <span class="key">"dataset_name"</span>: <span class="string">"synthetic-schema-example"</span>,
    <span class="key">"checksum_sha256"</span>: <span class="string">"c34cb34a18fc0c4075071f0b0fd8a34830bdacb80351e9384a1f3d8c485b4f5b"</span>,
    <span class="key">"columns"</span>: [<span class="string">"example_name"</span>, <span class="string">"example_value"</span>],
    <span class="key">"record_count"</span>: <span class="number">1</span>,
    <span class="key">"processing_status"</span>: <span class="string">"inspected_schema_only"</span>
  }]
}</pre>
    </div>
  </div>
</div>
</body>
</html>
`;

  await page.setContent(htmlContent);
  await page.waitForTimeout(500);

  const windowEl = page.locator(".window");
  await windowEl.screenshot({
    path: path.join(screenshotsDir, "cli-demo.png"),
  });

  await browser.close();
  console.log("cli-demo.png captured successfully.");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
