import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { afterEach } from "vitest";

// Route-level code splitting adds a dynamic import before a page appears.
// Keep the default short, but give lazy chunks time to resolve under load.
configure({ asyncUtilTimeout: 3000 });

afterEach(cleanup);
