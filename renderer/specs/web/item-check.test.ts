import { CLIENT_STRINGS as _$, init } from "@/assets/data";
import { __testExports } from "@/web/item-check/hotkeyable-actions";
import { setupTests } from "@specs/vitest.setup";
import { beforeEach, describe, expect, it } from "vitest";

describe("encodePoe2dbUri", () => {
  it("should encode all spaces", () => {
    const result = __testExports.encodePoe2dbUri("a b c");
    expect(result).toBe("a_b_c");
  });

  it("should remove all single quotes", () => {
    const result = __testExports.encodePoe2dbUri("a'b'c");
    expect(result).toBe("abc");
  });

  it("should do both", () => {
    const result = __testExports.encodePoe2dbUri("a'b c");
    expect(result).toBe("ab_c");
  });

  it("should leave all others unchanged", () => {
    const result = __testExports.encodePoe2dbUri("A/b-cö");
    expect(result).toBe("A/b-cö");
  });
});

describe("removeCannotUseSection", () => {
  beforeEach(async () => {
    setupTests();
    await init("en");
  });

  const usable = [
    "Item Class: Staves",
    "Rarity: Rare",
    "Grim Beam",
    "Chiming Staff",
    "--------",
    "Item Level: 65",
    "",
  ];

  it.each([
    ["LF", "\n"],
    ["CRLF", "\r\n"],
  ])("should remove the line and its separator (%s)", (_, eol) => {
    const unusable = [
      ...usable.slice(0, 2),
      _$.CANNOT_USE_ITEM,
      "--------",
      ...usable.slice(2),
    ];
    const result = __testExports.removeCannotUseSection(unusable.join(eol));
    expect(result).toBe(usable.join(eol));
  });

  it("should leave usable items unchanged", () => {
    const text = usable.join("\n");
    expect(__testExports.removeCannotUseSection(text)).toBe(text);
  });
});
