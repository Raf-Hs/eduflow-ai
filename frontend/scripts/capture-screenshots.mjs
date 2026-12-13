/**
 * Capture screenshots of the running EduFlow AI app for the README.
 *
 * Prerequisites: backend on :8000, frontend on :3000, `npx playwright install chromium`.
 * Usage: npm run screenshots
 */
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const BASE = process.env.E2E_BASE_URL ?? "http://localhost:3000";
const OUT = path.resolve(process.cwd(), "..", "docs", "screenshots");
fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  deviceScaleFactor: 1,
});

await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
await page.screenshot({ path: path.join(OUT, "01-login.png"), fullPage: true });

await page.getByLabel("Email").fill("advisor@eduflow.demo");
await page.getByLabel("Password").fill("Advisor123!");
await page.getByRole("button", { name: "Sign in" }).click();
await page.getByRole("heading", { name: "Dashboard" }).waitFor();
await page.waitForTimeout(2500);

const shots = [
  ["/", "02-dashboard"],
  ["/students", "03-students"],
  ["/students/11391", "04-student-profile"],
  ["/success", "05-student-success"],
  ["/analytics", "06-analytics"],
  ["/assistant", "07-assistant"],
  ["/reports", "08-reports"],
];

for (const [route, name] of shots) {
  await page.goto(`${BASE}${route}`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: true });
  console.log(`captured ${name}`);
}

await browser.close();
console.log(`screenshots written to ${OUT}`);
