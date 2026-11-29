import { expect, test } from "@playwright/test";

const token = `e30.${Buffer.from(JSON.stringify({ exp: Math.floor(Date.now() / 1000) + 3600 })).toString("base64url")}.signature`;
const api = "https://trackflow-api.test";

async function seedToken(page: import("@playwright/test").Page) {
  await page.addInitScript((value) => localStorage.setItem("trackflow_access_token", value), token);
}

test("login guarda el token y respeta next local", async ({ page }) => {
  await page.route(`${api}/auth/login`, async (route) => {
    expect(route.request().postDataJSON()).toEqual({ email: "user@example.com", password: "password123" });
    await route.fulfill({ json: { access_token: token, token_type: "bearer" } });
  });
  await page.goto("/login?next=%2Faccount%2Fprofile");
  await page.getByLabel("Email").fill("user@example.com");
  await page.getByLabel("Contraseña").fill("password123");
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page).toHaveURL(/\/account\/profile$/);
  await expect.poll(() => page.evaluate(() => localStorage.getItem("trackflow_access_token"))).toBe(token);
});

test("registro crea cuenta, inicia sesión y guarda token", async ({ page }) => {
  await page.route(`${api}/users`, async (route) => {
    expect(route.request().postDataJSON()).toMatchObject({ email: "new@example.com", password: "password123" });
    await route.fulfill({ status: 201, json: { id: "user-1" } });
  });
  await page.route(`${api}/auth/login`, async (route) => route.fulfill({ json: { access_token: token } }));
  await page.goto("/register");
  await page.getByLabel("Email").fill("new@example.com");
  await page.getByLabel(/Contraseña/).fill("password123");
  await page.getByRole("button", { name: "Registrarme" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect.poll(() => page.evaluate(() => localStorage.getItem("trackflow_access_token"))).toBe(token);
});

test("guard redirige sin token y mantiene next", async ({ page }) => {
  await page.goto("/account/profile");
  await expect(page).toHaveURL(/\/login\?next=%2Faccount%2Fprofile$/);
});

test("perfil carga/actualiza con bearer y logout elimina token", async ({ page }) => {
  await seedToken(page);
  await page.route(`${api}/auth/me`, async (route) => {
    expect(route.request().headers().authorization).toBe(`Bearer ${token}`);
    await route.fulfill({ json: { email: "user@example.com", profile: { name: "Ana", phone: null, address: null } } });
  });
  await page.route(`${api}/profiles/me`, async (route) => {
    expect(route.request().headers().authorization).toBe(`Bearer ${token}`);
    await route.fulfill({ json: { name: "Bea", phone: null, address: null } });
  });
  await page.goto("/account/profile");
  await expect(page.getByText("user@example.com")).toBeVisible();
  await page.getByLabel("Nombre").fill("Bea");
  await page.getByRole("button", { name: "Guardar cambios" }).click();
  await expect(page.getByText("Perfil actualizado correctamente.")).toBeVisible();
  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await expect.poll(() => page.evaluate(() => localStorage.getItem("trackflow_access_token"))).toBeNull();
});

test("una respuesta 401 elimina token y devuelve al login", async ({ page }) => {
  await page.goto("/login");
  await page.evaluate((value) => localStorage.setItem("trackflow_access_token", value), token);
  await page.route(`${api}/auth/me`, async (route) => route.fulfill({ status: 401, json: { detail: "Unauthorized" } }));
  await page.goto("/account/profile");
  await expect(page).toHaveURL(/\/login$/);
  await expect.poll(() => page.evaluate(() => localStorage.getItem("trackflow_access_token"))).toBeNull();
});

test("backoffice público del Hito 1 abre sin token", async ({ page }) => {
  await page.goto("file:///workspaces/alvaroferrufino-monorepo-trackflow/uis/backoffice/index.html");
  await expect(page.getByRole("heading", { name: "Analizador de Incidencias" })).toBeVisible();
  expect(await page.locator("body").innerText()).not.toContain("Iniciar sesión");
});
