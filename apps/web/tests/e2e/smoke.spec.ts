import { test, expect } from "@playwright/test";

test("home page shows questionnaire form", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Home Stylist MVP")).toBeVisible();
  await expect(page.locator("textarea")).toBeVisible();
});
