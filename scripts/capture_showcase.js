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
    viewport: { width: 1440, height: 960 },
    deviceScaleFactor: 2,
    colorScheme: "dark",
  });

  const page = await context.newPage();

  console.log("Navigating to http://127.0.0.1:3000 ...");
  await page.goto("http://127.0.0.1:3000", { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);

  // 1. Primary Showcase Screenshot (overview.png)
  console.log("Capturing overview.png ...");
  await page.screenshot({
    path: path.join(screenshotsDir, "overview.png"),
    fullPage: false,
  });

  // 2. Station Selection Screenshot (station-selection.png)
  console.log("Selecting station D-03 (Central Loop) ...");
  // Click on row for Central Loop
  const row = page.getByRole("row", { name: /Central Loop/ });
  if ((await row.count()) > 0) {
    await row.first().click();
    await page.waitForTimeout(600);
  }
  await page.screenshot({
    path: path.join(screenshotsDir, "station-selection.png"),
    fullPage: false,
  });

  // 3. Search and Filtering Screenshot (search-and-filter.png)
  console.log("Applying search filter 'Market' ...");
  const searchInput = page.getByLabel("Find a station");
  await searchInput.fill("Market");
  await page.waitForTimeout(800);
  await page.screenshot({
    path: path.join(screenshotsDir, "search-and-filter.png"),
    fullPage: false,
  });

  // Reset search
  await searchInput.fill("");
  await page.waitForTimeout(500);

  // 4. Station Table & Metrics View (station-table.png)
  console.log("Scrolling to Station Table ...");
  const tableSection = page.locator("section.table-section");
  if ((await tableSection.count()) > 0) {
    await tableSection.scrollIntoViewIfNeeded();
    await page.waitForTimeout(500);
    await page.screenshot({
      path: path.join(screenshotsDir, "station-table.png"),
      fullPage: false,
    });
  }

  // 5. Methodology Page (methodology.png)
  console.log("Navigating to /methodology ...");
  await page.goto("http://127.0.0.1:3000/methodology", {
    waitUntil: "networkidle",
  });
  await page.waitForTimeout(800);
  await page.screenshot({
    path: path.join(screenshotsDir, "methodology.png"),
    fullPage: false,
  });

  await browser.close();
  console.log("All screenshots captured successfully in docs/screenshots/");
}

main().catch((err) => {
  console.error("Error capturing screenshots:", err);
  process.exit(1);
});
