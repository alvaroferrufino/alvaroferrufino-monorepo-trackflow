import { hasDuplicateEmail } from "../app/lib/candidate-duplicates";

jest.mock("../app/lib/auth", () => ({
  apiUrl: (path: string) => `/api${path.startsWith("/") ? path : `/${path}`}`,
  protectedApiFetch: (...args: Parameters<typeof fetch>) => fetch(...args),
}));

function mockResponse(status: number, body: unknown): Response {
  return {
    status,
    ok: status >= 200 && status < 300,
    json: async () => body,
  } as Response;
}

describe("hasDuplicateEmail", () => {
  afterEach(() => jest.restoreAllMocks());

  function mockFetch(response: Response) {
    Object.defineProperty(globalThis, "fetch", {
      configurable: true,
      value: jest.fn().mockResolvedValue(response),
    });
  }

  it("finds an email regardless of case or surrounding whitespace", async () => {
    mockFetch(mockResponse(200, {
      data: [{ id: "candidate-1", email: "Ada@Example.com " }], total: 1,
    }));

    await expect(hasDuplicateEmail("https://trackflow.test", " ada@example.com ")).resolves.toBe(true);
  });

  it("returns false when the email is not present", async () => {
    mockFetch(mockResponse(200, { data: [{ id: "candidate-1", email: "other@example.com" }], total: 1 }));

    await expect(hasDuplicateEmail("https://trackflow.test", "new@example.com")).resolves.toBe(false);
  });

  it("throws when the candidate service is unavailable", async () => {
    mockFetch(mockResponse(503, {}));

    await expect(hasDuplicateEmail("https://trackflow.test", "new@example.com"))
      .rejects.toThrow("HTTP 503");
  });

  it("throws instead of declaring a duplicate-free pipeline when the payload is malformed", async () => {
    mockFetch(mockResponse(200, { data: [], total: "unknown" }));

    await expect(hasDuplicateEmail("https://trackflow.test", "new@example.com"))
      .rejects.toThrow("pipeline válido");
  });
});
