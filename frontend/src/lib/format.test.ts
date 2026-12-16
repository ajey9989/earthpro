import { describe, expect, it } from "vitest";
import { bbox, day, label, previewUrl, value } from "./format";

describe("format helpers", () => {
  it("labels keys and handles missing values", () => {
    expect(label("decline_area_ha")).toBe("Decline area ha");
    expect(value(null)).toBe("—");
    expect(day("2024-02-10T05:00:00Z")).toBe("2024-02-10");
  });
  it("computes a bbox and a preview URL", () => {
    const box = bbox({ coordinates: [[[1, 2], [3, 2], [3, 4], [1, 2]]] });
    expect(box).toEqual([1, 2, 3, 4]);
    expect(previewUrl("hls2-s30", "item", box)).toContain("bbox/1,2,3,4.png?collection=hls2-s30");
  });
});
