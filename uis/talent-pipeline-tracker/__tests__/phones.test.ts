import { getPhoneFields, internationalPhone } from "../app/lib/phones";

describe("internationalPhone", () => {
  it("converts a valid Spanish national number to E.164", () => {
    expect(internationalPhone("600 123 456", "ES")).toBe("+34600123456");
  });

  it("rejects impossible or unsupported input", () => {
    expect(internationalPhone("123", "ES")).toBeNull();
    expect(internationalPhone("600abc456", "ES")).toBeNull();
    expect(internationalPhone("+14155552671", "ES")).toBeNull();
  });
});

describe("getPhoneFields", () => {
  it("preserves a preferred country sharing the phone calling code", () => {
    expect(getPhoneFields("+14155552671", "CA")).toEqual({
      country: "CA",
      number: "4155552671",
    });
  });

  it("uses the fallback for absent phone data", () => {
    expect(getPhoneFields(null, "ES")).toEqual({ country: "ES", number: "" });
  });
});
