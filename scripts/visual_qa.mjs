import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import playwright from "/opt/homebrew/lib/node_modules/playwright/index.js";

const { chromium } = playwright;
const root = path.resolve(import.meta.dirname, "..");
const reportPath = path.resolve(process.argv[2] || path.join(root, "reports", "quality-report.html"));
const imageDir = path.resolve(process.argv[3] || path.join(root, "docs", "images"));
const images = [];
let browser;

function digest(filePath) {
  return crypto.createHash("sha256").update(fs.readFileSync(filePath)).digest("hex");
}

async function capture(page, filename, options = {}) {
  const outputPath = path.join(imageDir, filename);
  await page.screenshot({ path: outputPath, animations: "disabled", ...options });
  images.push({ path: path.relative(root, outputPath), sha256: digest(outputPath) });
}

async function inspectViewport(page, viewport, label) {
  await page.setViewportSize(viewport);
  await page.goto(pathToFileURL(reportPath).href, { waitUntil: "load", timeout: 10000 });
  await page.waitForFunction(() => document.fonts.status === "loaded", { timeout: 5000 });
  const geometry = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
    candidates: document.querySelectorAll(".candidate").length,
    visibleCandidates: document.querySelectorAll(".candidate:not([hidden])").length,
    openCandidates: document.querySelectorAll(".candidate[open]").length,
  }));
  if (geometry.scrollWidth > geometry.clientWidth + 1) {
    throw new Error(`${label} horizontal overflow: ${JSON.stringify(geometry)}`);
  }
  if (geometry.candidates !== 4 || geometry.visibleCandidates !== 4 || geometry.openCandidates < 1) {
    throw new Error(`${label} candidate composition failed: ${JSON.stringify(geometry)}`);
  }
  return geometry;
}

try {
  fs.mkdirSync(imageDir, { recursive: true });
  browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const errors = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(`console: ${message.text()}`);
  });
  page.on("pageerror", (error) => errors.push(`page: ${error.message}`));

  const desktop = await inspectViewport(page, { width: 1440, height: 1000 }, "desktop");
  await capture(page, "quality-gate-desktop-overview.png", { clip: { x: 0, y: 0, width: 1440, height: 1000 } });

  await page.selectOption("#decision-filter", "fail");
  await page.fill("#candidate-search", "campaign");
  await page.selectOption("#category-filter", "performance");
  await page.selectOption("#kind-filter", "regression");
  await page.waitForFunction(() => document.querySelectorAll(".candidate:not([hidden])").length === 1, { timeout: 3000 });
  const campaign = page.locator('.candidate[data-search*="campaign landing"]');
  await campaign.evaluate((element) => { element.open = true; });
  await campaign.scrollIntoViewIfNeeded();
  const campaignBox = await campaign.boundingBox();
  await capture(page, "quality-gate-evidence.png", {
    clip: { ...campaignBox, height: Math.min(campaignBox.height, 860) },
  });

  await page.fill("#candidate-search", "no such release");
  await page.waitForFunction(() => !document.querySelector("#empty-state").hidden, { timeout: 3000 });
  await page.fill("#candidate-search", "");
  await page.selectOption("#decision-filter", "");
  await page.selectOption("#category-filter", "");
  await page.selectOption("#kind-filter", "");
  const firstSummary = page.locator(".candidate summary").first();
  await firstSummary.focus();
  const initialOpen = await firstSummary.evaluate((element) => element.parentElement.open);
  await page.keyboard.press("Enter");
  const toggledOpen = await firstSummary.evaluate((element) => element.parentElement.open);
  if (initialOpen === toggledOpen) throw new Error("Keyboard disclosure did not toggle.");
  await page.keyboard.press("Enter");

  const mobile = await inspectViewport(page, { width: 390, height: 844 }, "mobile");
  await capture(page, "quality-gate-mobile.png");

  await page.setViewportSize({ width: 1280, height: 640 });
  await page.goto(pathToFileURL(reportPath).href, { waitUntil: "load", timeout: 10000 });
  await capture(page, "web-quality-gate-social-preview.png", { clip: { x: 0, y: 0, width: 1280, height: 640 } });

  if (errors.length) throw new Error(errors.join("\n"));
  const manifest = {
    generated_at: new Date().toISOString(),
    report: { path: path.relative(root, reportPath), sha256: digest(reportPath) },
    viewports: { desktop, mobile },
    images,
  };
  fs.writeFileSync(path.join(imageDir, "visual-manifest.json"), `${JSON.stringify(manifest, null, 2)}\n`);
  console.log(JSON.stringify({ status: "passed", images: images.length, desktop, mobile }));
} finally {
  await browser?.close();
}
