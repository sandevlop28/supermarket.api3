import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import process from "node:process";
import path from "node:path";
import os from "node:os";
const browser = await chromium.launch({ channel: "msedge", headless: true });
const page = await browser.newPage({ viewport: { width: 1366, height: 830 } });
page.setDefaultTimeout(5000);
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
const click = (name) => page.getByRole("button", { name, exact: true }).click();
const tab = (name) => page.getByRole("link", { name, exact: true }).click();
const see = (text) => page.getByText(text, { exact: true }).first().waitFor();
const shot = (name) =>
  page.screenshot({
    path: path.join(os.tmpdir(), "market-lane-" + name + ".png"),
  });
try {
  await page.goto("http://127.0.0.1:15361/");
  await see("Welcome back");
  await shot("login");
  await page.fill("[name=username]", process.env.TEST_LOGIN);
  await page.fill("[name=password]", process.env.TEST_PASS);
  await click("Sign in");
  await see("Sales overview");
  await tab("Products");
  await click("Add product");
  await page.fill("[name=name]", "Aavin Milk");
  await page.fill("[name=barcode]", process.env.TEST_LOGIN);
  await page.selectOption("[name=category_id]", {
    label: "Dairy " + process.env.TEST_LOGIN,
  });
  await page.fill("[name=price]", "30");
  await click("Create product");
  await see("Product added");
  await tab("Inventory");
  await click("Add stock");
  await page.fill("[name=quantity]", "10");
  await click("Confirm stock");
  await see("Stock received");
  await tab("POS billing");
  await page.locator(".tiles button").first().click();
  await click("Increase");
  await click("Complete sale");
  await see("Print receipt");
  assert.match(await page.locator(".paper").innerText(), /60.00/);
  await page.emulateMedia({ media: "print" });
  const receipt = await page.pdf({ format: "A4" });
  assert.ok(receipt.length > 5000);
  await page.emulateMedia({ media: "screen" });
  await click("Close");
  await tab("Sales history");
  await click("View receipt");
  await see("Print receipt");
  await click("Close");
  await tab("Inventory");
  await see("8");
  await tab("Dashboard");
  await see("Sales overview");
  await page.waitForSelector(".recharts-surface");
  await page.waitForTimeout(1600);
  await shot("dashboard");
  for (const width of [1024, 390]) {
    await page.setViewportSize({ width, height: 840 });
    await page.waitForTimeout(400);
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
    );
  }
  await click("Sign out");
  await see("Welcome back");
  assert.deepEqual(errors, []);
  console.log(
    "Browser flow passed: login, create, stock, sale, print, reprint, remaining units, dashboard, logout.",
  );
} finally {
  await browser.close();
}
