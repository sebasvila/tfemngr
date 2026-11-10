import { describe, expect, it } from "vitest";

import { sortDirectoryPeople } from "./directoryOrder";

describe("directory order", () => {
  it("sorts by the displayed name, then by email", () => {
    const people = [
      { display_name: "Zoe Archer", email: "zoe@example.com" },
      { display_name: "Ada Student", email: "ada@example.com" },
      { display_name: "Ada Student", email: "ada2@example.com" },
    ];
    expect(sortDirectoryPeople(people, "en").map((person) => person.email)).toEqual([
      "ada@example.com",
      "ada2@example.com",
      "zoe@example.com",
    ]);
  });
});
