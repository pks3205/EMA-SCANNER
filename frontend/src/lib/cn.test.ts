import { describe, expect, it } from "vitest";
import { alignColor, fmt, qualityColor } from "./cn";

describe("formatters", () => {
  it("formats numbers in en-IN", () => {
    expect(fmt(1234.5)).toContain("1,234");
    expect(fmt(null)).toBe("—");
  });
  it("maps alignment colors", () => {
    expect(alignColor("Bullish")).toContain("bull");
    expect(alignColor("Bearish")).toContain("bear");
  });
  it("never uses buy/sell labels", () => {
    expect(qualityColor("Excellent")).not.toContain("BUY");
    expect(qualityColor("Weak")).not.toContain("SELL");
  });
});
