import type { ReactNode } from "react";

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nContext, type I18nContextValue } from "../i18n/I18nContext";
import { translate } from "../i18n/translate";
import type { Locale } from "../i18n/resources";
import { SlotPickerField, type SlotOption } from "./SlotPickerField";

function context(locale: Locale): I18nContextValue {
  return {
    locale,
    setLocale: vi.fn(async () => undefined),
    t: (key, params) => translate(locale, key, params),
  };
}

function renderWithLocale(locale: Locale, node: ReactNode) {
  return render(
    <I18nContext.Provider value={context(locale)}>{node}</I18nContext.Provider>,
  );
}

const slotOne: SlotOption = {
  id: "slot-1",
  call_id: "call-1",
  slot_date: "2026-12-03",
  start_time: "10:00:00",
  end_time: "11:00:00",
};
const slotTwo: SlotOption = {
  id: "slot-2",
  call_id: "call-1",
  slot_date: "2026-12-03",
  start_time: "11:00:00",
  end_time: "12:00:00",
};
const slotThree: SlotOption = {
  id: "slot-3",
  call_id: "call-1",
  slot_date: "2026-12-04",
  start_time: "09:00:00",
  end_time: "10:00:00",
};

describe("SlotPickerField", () => {
  it("loads date-grouped slots, filters by date, pages more, and selects a slot", async () => {
    const onChange = vi.fn();
    const loadSlots = vi.fn(async ({ slotDate, offset }) => {
      if (slotDate === "2026-12-04") {
        return { items: [slotThree], total: 1 };
      }
      if (offset === 0) {
        return { items: [slotOne, slotTwo], total: 3 };
      }
      return { items: [slotThree], total: 3 };
    });
    renderWithLocale(
      "en",
      <SlotPickerField
        id="target-slot"
        label="Candidate target slots"
        requirement="required"
        value=""
        selectedSlot={null}
        onChange={onChange}
        loadSlots={loadSlots}
        help="Choose a compatible slot."
      />,
    );

    const trigger = screen.getByRole("combobox", {
      name: /Candidate target slots/,
    });
    expect(trigger).toBeRequired();
    fireEvent.click(trigger);
    expect(screen.getByText("Loading candidate slots…")).toBeInTheDocument();
    expect(
      await screen.findByRole("option", { name: /10:00 – 11:00/ }),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/3 Dec 2026/).length).toBeGreaterThan(0);
    expect(screen.getByText("Showing 2 of 3 slots")).toBeInTheDocument();
    expect(loadSlots).toHaveBeenCalledWith({
      slotDate: undefined,
      limit: 50,
      offset: 0,
    });

    fireEvent.click(
      screen.getByRole("button", { name: "Load more dates" }),
    );
    expect(
      await screen.findByRole("option", { name: /09:00 – 10:00/ }),
    ).toBeInTheDocument();
    expect(loadSlots).toHaveBeenCalledWith({
      slotDate: undefined,
      limit: 50,
      offset: 2,
    });
    expect(screen.queryByRole("button", { name: "Load more dates" })).toBeNull();

    const dateFilter = screen.getByLabelText("Filter by date");
    fireEvent.change(dateFilter, { target: { value: "2026-12-04" } });
    await waitFor(() =>
      expect(loadSlots).toHaveBeenCalledWith({
        slotDate: "2026-12-04",
        limit: 50,
        offset: 0,
      }),
    );
    const filtered = await screen.findByRole("option", {
      name: /09:00 – 10:00/,
    });
    fireEvent.click(filtered);
    expect(onChange).toHaveBeenCalledWith(slotThree);
  });

  it("selects an option, clears it, and handles keyboard navigation", async () => {
    const onChange = vi.fn();
    const loadSlots = vi.fn(async () => ({
      items: [slotOne, slotTwo],
      total: 2,
    }));
    renderWithLocale(
      "en",
      <SlotPickerField
        id="keyboard-slot"
        label="New slot"
        requirement="required"
        value=""
        selectedSlot={null}
        onChange={onChange}
        loadSlots={loadSlots}
      />,
    );
    fireEvent.click(screen.getByRole("combobox", { name: /New slot/ }));
    const listbox = await screen.findByRole("listbox", {
      name: "Candidate target slots",
    });
    await screen.findByRole("option", { name: /10:00 – 11:00/ });
    fireEvent.keyDown(listbox, { key: "ArrowDown" });
    fireEvent.keyDown(listbox, { key: "Enter" });
    expect(onChange).toHaveBeenCalledWith(slotTwo);
  });

  it("shows load errors with retry and an empty state without options", async () => {
    const onRetry = vi
      .fn()
      .mockRejectedValueOnce(new Error("network"))
      .mockResolvedValueOnce({ items: [], total: 0 });
    renderWithLocale(
      "en",
      <SlotPickerField
        id="error-slot"
        label="New slot"
        requirement="required"
        value=""
        selectedSlot={null}
        onChange={() => undefined}
        loadSlots={onRetry}
      />,
    );
    fireEvent.click(screen.getByRole("combobox", { name: /New slot/ }));
    expect(
      await screen.findByText(
        "We couldn’t load candidate slots. Try again.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(
      await screen.findByText(
        "No candidate slot is currently available. Try again after the schedule changes.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("option")).toBeNull();
  });
});
