import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";
import ts from "typescript";

function createAuth() {
  const storage = new Map();
  const redirects = [];
  const requests = [];
  let status = 200;
  const window = {
    localStorage: {
      getItem: (key) => storage.get(key) ?? null,
      setItem: (key, value) => storage.set(key, value),
      removeItem: (key) => storage.delete(key),
    },
    location: { pathname: "/", replace: (url) => redirects.push(url) },
  };
  const source = readFileSync(new URL("../app/lib/auth.ts", import.meta.url), "utf8");
  const code = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText;
  const exports = {};
  vm.runInNewContext(code, {
    exports, window, Headers,
    require: () => ({ useRouter: () => ({ replace: (url) => redirects.push(url) }) }),
    fetch: async (input, init) => {
      requests.push({ input, init });
      return { status };
    },
  });
  return { auth: exports, redirects, requests, setStatus: (value) => { status = value; } };
}

test("protected requests include the stored token and preserve other headers", async () => {
  const { auth, requests, redirects } = createAuth();
  auth.saveToken("trackflow-token");
  assert.equal(auth.getToken(), "trackflow-token");
  await auth.protectedApiFetch("/records", { headers: { "Content-Type": "application/json" } });
  assert.equal(requests[0].init.headers.get("Authorization"), "Bearer trackflow-token");
  assert.equal(requests[0].init.headers.get("Content-Type"), "application/json");
  assert.equal(redirects.length, 0);
});

test("401 clears the token and redirects; other errors do not", async () => {
  const { auth, redirects, setStatus } = createAuth();
  auth.saveToken("trackflow-token");
  setStatus(403);
  await auth.protectedApiFetch("/records");
  assert.equal(auth.getToken(), "trackflow-token");
  assert.equal(redirects.length, 0);
  setStatus(401);
  await auth.protectedApiFetch("/records");
  assert.equal(auth.getToken(), null);
  assert.equal(redirects[0], "/login");
});

test("logout clears the token and redirects", () => {
  const { auth, redirects } = createAuth();
  auth.saveToken("trackflow-token");
  auth.logout();
  assert.equal(auth.getToken(), null);
  assert.equal(redirects[0], "/login");
});