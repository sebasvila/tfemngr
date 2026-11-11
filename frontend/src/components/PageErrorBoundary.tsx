import { Component, type ErrorInfo, type ReactNode } from "react";

import { I18nContext } from "../i18n/I18nContext";

type Props = {
  children: ReactNode;
};

type State = {
  hasError: boolean;
};

/**
 * Keeps page-level render and lazy-chunk failures inside the application shell.
 * Navigating to another route remounts the boundary; Retry also resets it.
 */
export class PageErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Page render failed", error, info.componentStack);
  }

  private retry = () => {
    this.setState({ hasError: false });
  };

  render() {
    if (!this.state.hasError) {
      return this.props.children;
    }
    return (
      <I18nContext.Consumer>
        {(i18n) =>
          i18n ? (
            <section className="standalone-message" role="alert">
              <div className="message-card">
                <p className="eyebrow">
                  {i18n.t("routeError.eyebrow", { status: 500 })}
                </p>
                <h1>{i18n.t("routeError.titleFallback")}</h1>
                <p>{i18n.t("routeError.detailFallback")}</p>
                <div className="link-row">
                  <button
                    type="button"
                    className="button"
                    onClick={this.retry}
                  >
                    {i18n.t("common.tryAgain")}
                  </button>
                  <button
                    type="button"
                    className="button button-secondary"
                    onClick={() => window.location.reload()}
                  >
                    {i18n.t("routeError.reload")}
                  </button>
                </div>
              </div>
            </section>
          ) : null
        }
      </I18nContext.Consumer>
    );
  }
}
