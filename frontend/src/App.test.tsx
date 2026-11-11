import { screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "./test/api";
import { installFetchMock } from "./test/http";
import { renderRoute } from "./test/renderRoute";

describe("App", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    installFetchMock(appRoutes(null));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
  });

  it("renders a public sign-in landing without runtime metadata", () => {
    renderRoute("/");

    expect(screen.getByRole("heading", { name: "Thesis office" })).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: "Sign in" }).length).toBeGreaterThan(0);
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
    expect(screen.queryByText("0006_outbox_request_id")).not.toBeInTheDocument();
  });

  it("renders the not-found page for an unknown route", async () => {
    renderRoute("/does-not-exist");

    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return home" })).toHaveAttribute(
      "href",
      "/",
    );
  });

  it("does not request system metadata for an anonymous visitor", async () => {
    const fetchMock = installFetchMock(appRoutes(null));

    renderRoute("/");
    await screen.findByRole("heading", { name: "Thesis office" });
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalled();
    });
    const requestedPaths = fetchMock.mock.calls.map(([input]) => {
      const url = input instanceof Request ? input.url : String(input);
      return new URL(url, window.location.origin).pathname;
    });
    expect(requestedPaths).not.toContain("/health/ready");
    expect(requestedPaths).not.toContain("/api/v1/system/info");
  });
});
