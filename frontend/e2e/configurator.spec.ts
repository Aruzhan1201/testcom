import { test, expect } from "@playwright/test";

test("renders configurator shell", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Sling Configurator" })).toBeVisible();
});
