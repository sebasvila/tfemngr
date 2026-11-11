import { Suspense, type ReactNode } from "react";

import { useI18n } from "../../../i18n";

export function DrawerBoundary({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  return (
    <Suspense
      fallback={
        <p className="loading-line" role="status">
          {t("common.loading")}
        </p>
      }
    >
      {children}
    </Suspense>
  );
}
