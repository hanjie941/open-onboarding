import { expect, test } from "vitest";
import fixture from "./fixture.json";

test("the bundled replay covers both merchant types and the publish gate", () => {
  expect(fixture.fictional).toBe(true);
  expect(fixture.merchants).toHaveLength(2);

  const lumen = fixture.merchants.find((item) => item.packet.merchant_id === "lumen-kayak");
  const noodles = fixture.merchants.find((item) => item.packet.merchant_id === "pepperlane-noodles");
  expect(lumen?.packet.merchant_type).toBe("tours");
  expect(noodles?.packet.merchant_type).toBe("food_and_beverage");
  expect(lumen?.final.published).toBe(false);
  expect(noodles?.final.published).toBe(true);

  expect(lumen?.pipeline.tool_log.map((entry) => entry.tool)).toEqual([
    "load_packet",
    "extract_listing",
    "check_quotes",
    "review_compliance",
    "update_tracking",
  ]);
  expect(lumen?.pipeline.draft.dropped_fields.map((item) => item.reason).sort()).toEqual([
    "instruction_span",
    "quote_not_in_source",
  ]);
  expect(noodles?.final.tool_log.at(-1)?.detail).toBe("published");
});
