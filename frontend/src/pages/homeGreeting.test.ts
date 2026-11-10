import { describe, expect, it } from "vitest";

import { greetingKey } from "./homeGreeting";

describe("home greeting", () => {
  it("keeps the English greeting neutral", () => {
    expect(greetingKey("en", new Date("2026-11-11T06:00:00Z"))).toBe("home.greeting");
    expect(greetingKey("en", new Date("2026-11-11T21:00:00Z"))).toBe("home.greeting");
  });

  it("uses the school hour for the Catalan greeting", () => {
    expect(greetingKey("ca", new Date("2026-11-11T10:00:00Z"))).toBe(
      "home.greetingMorning",
    );
    expect(greetingKey("ca", new Date("2026-11-11T12:00:00Z"))).toBe(
      "home.greetingAfternoon",
    );
    expect(greetingKey("ca", new Date("2026-11-11T20:00:00Z"))).toBe(
      "home.greetingEvening",
    );
  });
});
