import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../test/api";
import { makeSession, makeUser } from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const superuserSession = makeSession(
  makeUser({
    id: "user-superuser",
    person_id: "person-superuser",
    login_id: "admin",
    first_name: "Sami",
    last_name: "Superuser",
    display_name: "Sami Superuser",
    email: "admin@example.com",
    roles: ["SUPERUSER"],
    role_grants: [],
    mfa_enabled: true,
    mfa_required: true,
  }),
);

type Scheme = {
  id: string;
  level: "UNDERGRADUATE" | "MASTER";
  version_number: number;
  status: "DRAFT" | "ACTIVE" | "RETIRED";
  advisor_rubric_title: string;
  advisor_dimension_count: number;
  version: number;
  created_at: string;
  updated_at: string;
  activated_at: string | null;
  retired_at: string | null;
  created_by_user_id: string | null;
  activated_by_user_id: string | null;
  retired_by_user_id: string | null;
  advisor_weight_percent: number | null;
  committee_weight_percent: number | null;
  honors_threshold: null;
  rounding_rule: null;
  advisor_rubric: {
    id: string;
    kind: "ADVISOR";
    title: string;
    version: number;
    dimensions: Array<{
      id: string;
      position: number;
      title: string;
      description: string;
      weight_percent: number;
    }>;
  };
  committee_rubric: null;
};

function scheme(overrides: Partial<Scheme> = {}): Scheme {
  const id = overrides.id ?? "scheme-draft";
  return {
    id,
    level: "UNDERGRADUATE",
    version_number: 2,
    status: "DRAFT",
    advisor_rubric_title: "Undergraduate advisor rubric",
    advisor_dimension_count: 2,
    version: 1,
    created_at: "2026-12-20T09:00:00Z",
    updated_at: "2026-12-20T09:00:00Z",
    activated_at: null,
    retired_at: null,
    created_by_user_id: "user-clerkadmin",
    activated_by_user_id: null,
    retired_by_user_id: null,
    advisor_weight_percent: null,
    committee_weight_percent: null,
    honors_threshold: null,
    rounding_rule: null,
    advisor_rubric: {
      id: `${id}-rubric`,
      kind: "ADVISOR",
      title: "Undergraduate advisor rubric",
      version: 1,
      dimensions: [
        {
          id: `${id}-d1`,
          position: 1,
          title: "Analysis",
          description: "Analyse the problem",
          weight_percent: 50,
        },
        {
          id: `${id}-d2`,
          position: 2,
          title: "Writing",
          description: "Write clearly",
          weight_percent: 50,
        },
      ],
    },
    committee_rubric: null,
    ...overrides,
  };
}

describe("evaluation scheme administration", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("validates weights, saves a draft, and activates through confirmation", async () => {
    let draft = scheme();
    const patchBodies: unknown[] = [];
    const activateBodies: unknown[] = [];
    const active = scheme({
      id: "scheme-active",
      version_number: 1,
      status: "ACTIVE",
      version: 2,
      advisor_rubric_title: "Undergraduate advisor rubric v1",
      advisor_dimension_count: 2,
      activated_at: "2026-12-19T10:00:00Z",
    });
    installFetchMock(
      appRoutes(superuserSession, [
        route("GET", "/api/v1/evaluation-schemes", () =>
          jsonResponse({
            items: [draft, active],
            total: 2,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", `/api/v1/evaluation-schemes/${draft.id}`, () =>
          jsonResponse(draft),
        ),
        route("PATCH", `/api/v1/admin/evaluation-schemes/${draft.id}`, async (request) => {
          const body = (await request.clone().json()) as {
            version: number;
            advisor_rubric: { title: string; dimensions: Array<{ title: string; weight_percent: number }> };
          };
          patchBodies.push(body);
          draft = {
            ...draft,
            version: draft.version + 1,
            advisor_rubric_title: body.advisor_rubric.title,
            advisor_rubric: {
              ...draft.advisor_rubric,
              title: body.advisor_rubric.title,
              version: draft.advisor_rubric.version + 1,
              dimensions: body.advisor_rubric.dimensions.map((item, index) => ({
                id: `${draft.id}-d${index + 1}`,
                position: index + 1,
                title: item.title,
                description: "Description",
                weight_percent: item.weight_percent,
              })),
            },
          };
          return jsonResponse(draft);
        }),
        route(
          "POST",
          `/api/v1/admin/evaluation-schemes/${draft.id}/activate`,
          async (request) => {
            const body = await request.clone().json();
            activateBodies.push(body);
            draft = { ...draft, status: "ACTIVE", activated_at: "2026-12-20T12:00:00Z" };
            return jsonResponse(draft);
          },
        ),
      ]),
    );
    renderRoute("/admin/evaluation-schemes");
    const openDraft = await screen.findByRole("button", {
      name: "Open scheme version Undergraduate v2",
    });
    fireEvent.click(openDraft);

    const weightInputs = await screen.findAllByLabelText(/^Weight \(%\)/);
    fireEvent.change(weightInputs[0], { target: { value: "40" } });
    expect(
      await screen.findByText("Weights must total exactly 100%."),
    ).toBeInTheDocument();
    const save = screen.getByRole("button", { name: "Save draft" });
    expect(save).toBeDisabled();
    fireEvent.change(weightInputs[1], { target: { value: "60" } });
    expect(await screen.findByText("Weights total 100%.")).toBeInTheDocument();
    const titleInput = screen.getByLabelText(/^Rubric title\b/);
    fireEvent.change(titleInput, { target: { value: "Updated rubric" } });
    expect(save).not.toBeDisabled();
    fireEvent.click(save);
    await waitFor(() => expect(patchBodies.length).toBe(1));
    expect(patchBodies[0]).toMatchObject({
      version: 1,
      advisor_rubric: { title: "Updated rubric" },
    });
    expect(await screen.findByText("Draft saved.")).toBeInTheDocument();

    const activate = await screen.findByRole("button", {
      name: "Activate this version",
    });
    fireEvent.click(activate);
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Activate scheme" }),
    );
    await waitFor(() => expect(activateBodies.length).toBe(1));
    expect(activateBodies[0]).toEqual({ version: 2 });
    expect(
      await screen.findByText("Evaluation scheme activated."),
    ).toBeInTheDocument();
  });

  it("creates a draft copy from an existing scheme", async () => {
    const source = scheme({
      id: "scheme-master",
      level: "MASTER",
      version_number: 1,
      status: "ACTIVE",
      version: 2,
      advisor_rubric_title: "Master advisor rubric",
      advisor_dimension_count: 2,
    });
    const created = scheme({
      id: "scheme-master-draft",
      level: "MASTER",
      version_number: 2,
      advisor_rubric_title: "Master advisor rubric",
      advisor_dimension_count: 2,
    });
    let createBody: unknown = null;
    installFetchMock(
      appRoutes(superuserSession, [
        route("GET", "/api/v1/evaluation-schemes", () =>
          jsonResponse({ items: [source], total: 1, limit: 100, offset: 0 }),
        ),
        route("POST", "/api/v1/admin/evaluation-schemes", async (request) => {
          createBody = await request.clone().json();
          return jsonResponse(created, 201);
        }),
        route("GET", `/api/v1/evaluation-schemes/${created.id}`, () =>
          jsonResponse(created),
        ),
      ]),
    );
    renderRoute("/admin/evaluation-schemes");
    const levelSelect = await screen.findByLabelText(/^Degree level\b/);
    fireEvent.change(levelSelect, { target: { value: "MASTER" } });
    const sourceSelect = screen.getByLabelText(/^Copy from scheme\b/);
    fireEvent.change(sourceSelect, { target: { value: source.id } });
    fireEvent.click(screen.getByRole("button", { name: "Create draft" }));
    await waitFor(() => expect(createBody).not.toBeNull());
    expect(createBody).toEqual({
      level: "MASTER",
      copy_from_scheme_id: source.id,
    });
    expect(
      await screen.findByRole("heading", { name: "Master scheme v2" }),
    ).toBeInTheDocument();
  });

  it("renders a read-only rubric with stacked component descriptions", async () => {
    const active = scheme({
      id: "scheme-active",
      version_number: 1,
      status: "ACTIVE",
      version: 2,
      activated_at: "2026-12-19T10:00:00Z",
    });
    installFetchMock(
      appRoutes(superuserSession, [
        route("GET", "/api/v1/evaluation-schemes", () =>
          jsonResponse({ items: [active], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", `/api/v1/evaluation-schemes/${active.id}`, () =>
          jsonResponse(active),
        ),
      ]),
    );
    renderRoute("/admin/evaluation-schemes");

    fireEvent.click(
      await screen.findByRole("button", {
        name: "Open scheme version Undergraduate v1",
      }),
    );

    expect(
      await screen.findByRole("heading", {
        level: 3,
        name: "Undergraduate advisor rubric",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Active and retired schemes are read-only."),
    ).toBeInTheDocument();
    const dimension = screen
      .getByText("1. Analysis")
      .closest(".scheme-rubric-dimension");
    expect(dimension).not.toBeNull();
    const scope = within(dimension as HTMLElement);
    expect(scope.getByText("50%")).toBeInTheDocument();
    expect(scope.getByText("Analyse the problem")).toBeInTheDocument();
    expect(dimension?.querySelector(".scheme-rubric-dimension-head")).not.toBeNull();
    expect(document.querySelector("dl.facts")).toBeNull();
  });

  it.each([
    "CLERK_ADMIN",
    "CLERK_PLAIN",
    "TEACHER",
    "VICEDEAN",
    "DEGREE_COORDINATOR",
    "STUDENT",
  ] as const)("hides the page from %s", async (role) => {
    const otherUser = makeSession(
      makeUser({
        id: `user-${role.toLowerCase()}`,
        person_id: `person-${role.toLowerCase()}`,
        login_id: role.toLowerCase(),
        roles: [role],
        role_grants: [],
      }),
    );
    installFetchMock(appRoutes(otherUser));
    renderRoute("/admin/evaluation-schemes");
    expect(
      await screen.findByText("Not available for this account"),
    ).toBeInTheDocument();
  });
});
