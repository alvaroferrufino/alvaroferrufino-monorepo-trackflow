import { apiUrl, getToken, protectedApiFetch, saveToken } from "../app/lib/auth";

jest.mock("next/navigation", () => ({ useRouter: () => ({ replace: jest.fn() }) }));

function mockResponse(status: number, body = ""): Response {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: async () => JSON.parse(body),
  } as Response;
}

describe("apiUrl", () => {
  it("routes relative and absolute API paths through the proxy", () => {
    expect(apiUrl("records")).toBe("/api/records");
    expect(apiUrl("/records")).toBe("/api/records");
  });

  it("preserves the root API path", () => {
    expect(apiUrl("/")).toBe("/api/");
  });
});

describe("protectedApiFetch", () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.replaceState({}, "", "/candidates");
    jest.restoreAllMocks();
  });

  it("adds the saved bearer token and preserves caller headers", async () => {
    saveToken("valid-token");
    const fetchMock = jest.fn().mockResolvedValue(mockResponse(200));
    Object.defineProperty(globalThis, "fetch", { configurable: true, value: fetchMock });

    const response = await protectedApiFetch("/api/records", {
      headers: { "X-Request-Id": "request-1" },
    });

    expect(response.status).toBe(200);
    const init = fetchMock.mock.calls[0][1] as RequestInit;
    const headers = new Headers(init.headers);
    expect(headers.get("Authorization")).toBe("Bearer valid-token");
    expect(headers.get("X-Request-Id")).toBe("request-1");
  });

  it("clears the session after an unauthorized response", async () => {
    saveToken("expired-token");
    window.history.replaceState({}, "", "/login");
    Object.defineProperty(globalThis, "fetch", {
      configurable: true,
      value: jest.fn().mockResolvedValue(mockResponse(401)),
    });

    await protectedApiFetch("/api/records");

    expect(getToken()).toBeNull();
  });

  it("keeps the session when the request fails before receiving a response", async () => {
    saveToken("still-valid-token");
    Object.defineProperty(globalThis, "fetch", {
      configurable: true,
      value: jest.fn().mockRejectedValue(new Error("network unavailable")),
    });

    await expect(protectedApiFetch("/api/records")).rejects.toThrow("network unavailable");
    expect(getToken()).toBe("still-valid-token");
  });
});
