import { Component, type ErrorInfo, type ReactNode } from "react";

import { storedLocale, translate } from "../i18n";

type Props = {
  children: ReactNode;
};

type State = {
  hasError: boolean;
};

export class ShellErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Unhandled application error", error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      const locale = storedLocale();
      return (
        <main className="standalone-message" role="alert">
          <div className="message-card">
            <p className="eyebrow">{translate(locale, "errorBoundary.eyebrow")}</p>
            <h1>{translate(locale, "errorBoundary.title")}</h1>
            <p>{translate(locale, "errorBoundary.detail")}</p>
            <button type="button" className="button" onClick={() => window.location.reload()}>
              {translate(locale, "errorBoundary.reload")}
            </button>
          </div>
        </main>
      );
    }

    return this.props.children;
  }
}
