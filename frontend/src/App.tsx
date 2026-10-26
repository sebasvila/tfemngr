import { QueryClientProvider } from "@tanstack/react-query";
import { type ComponentProps, useState } from "react";
import { RouterProvider } from "react-router-dom";

import { createQueryClient } from "./app/queryClient";
import { createAppRouter } from "./app/routes";
import { AuthProvider } from "./auth/AuthProvider";
import { ShellErrorBoundary } from "./components/ShellErrorBoundary";
import { I18nProvider } from "./i18n/I18nProvider";

type AppProps = {
  router?: ComponentProps<typeof RouterProvider>["router"];
};

export default function App({ router }: AppProps = {}) {
  const [queryClient] = useState(createQueryClient);
  const [defaultRouter] = useState(createAppRouter);

  return (
    <ShellErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <I18nProvider>
            <RouterProvider router={router ?? defaultRouter} />
          </I18nProvider>
        </AuthProvider>
      </QueryClientProvider>
    </ShellErrorBoundary>
  );
}
