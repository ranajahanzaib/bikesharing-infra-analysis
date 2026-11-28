import { expect, test } from "@playwright/test";

const fixture = {
  label: "SYNTHETIC DEMONSTRATION — NOT OBSERVED BIXI OR OSM DATA",
  description:
    "Illustrative values and schematic locations only. No real research results are represented.",
  metadata: {
    dataset_snapshot: "synthetic-demo-test",
    analysis_version: "test-1",
    effective_date: null,
    coverage_start: null,
    coverage_end: null,
    sample_size: 3,
    metric_definition: "Synthetic test fixture values only.",
    evidence_quality: "synthetic_demo",
    warnings: ["No observed data are included in this browser test."],
  },
  stations: [
    {
      id: "D-01",
      name: "Canal West (demo)",
      x: 116,
      y: 180,
      trips: 184,
      protected_km: 2.4,
      connected: true,
    },
    {
      id: "D-02",
      name: "Market North (demo)",
      x: 246,
      y: 105,
      trips: 231,
      protected_km: 1.8,
      connected: true,
    },
    {
      id: "D-03",
      name: "Central Loop (demo)",
      x: 334,
      y: 222,
      trips: 305,
      protected_km: 3.1,
      connected: true,
    },
  ],
  segments: [
    { a: "D-01", b: "D-02", class: "protected" },
    { a: "D-02", b: "D-03", class: "painted" },
  ],
};

test("station search filters the synthetic atlas", async ({ page }) => {
  await page.route("**/api/v1/atlas**", async (route) => {
    const url = new URL(route.request().url());
    const query = (url.searchParams.get("q") ?? "").toLowerCase();
    const minTrips = Number(url.searchParams.get("min_trips") ?? 0);
    const stations = fixture.stations.filter(
      (station) =>
        (station.name.toLowerCase().includes(query) ||
          station.id.toLowerCase().includes(query)) &&
        station.trips >= minTrips,
    );
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        ...fixture,
        stations,
        metadata: { ...fixture.metadata, sample_size: stations.length },
      }),
    });
  });

  await page.goto("/");
  await expect(page.getByText(/SYNTHETIC DEMONSTRATION/).first()).toBeVisible();
  await expect(
    page.getByRole("row", { name: /D-01.*Canal West/ }),
  ).toBeVisible();

  await page.getByLabel("Find a station").fill("Central Loop");
  await expect(
    page.getByRole("row", { name: /D-03.*Central Loop/ }),
  ).toBeVisible();
  await expect(page.getByRole("row", { name: /D-01.*Canal West/ })).toHaveCount(
    0,
  );
});

test("station selection displays details in selection card", async ({
  page,
}) => {
  await page.route("**/api/v1/atlas**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(fixture),
    });
  });

  await page.goto("/");
  await expect(
    page.getByText(/Select a station in the diagram or table/),
  ).toBeVisible();

  await page.getByRole("row", { name: /D-01.*Canal West/ }).click();
  await expect(page.locator(".selection-name")).toHaveText("Canal West (demo)");
  await expect(page.getByText(/184 illustrative trips/)).toBeVisible();
  await expect(page.getByText(/Connected in fixture graph/)).toBeVisible();
});

test("navigates to methodology page and returns", async ({ page }) => {
  await page.route("**/api/v1/atlas**", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(fixture),
    });
  });

  await page.goto("/");
  await page.getByRole("link", { name: /Read the methodology/ }).click();
  await expect(page).toHaveURL(/\/methodology/);
  await expect(
    page.getByRole("heading", { name: /What the evidence/ }),
  ).toBeVisible();

  await page.getByRole("link", { name: /Return to the atlas/ }).click();
  await expect(page).toHaveURL("/");
});
