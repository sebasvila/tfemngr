import { Icon } from "../Icon";
import type { IconName } from "../iconRegistry";

export type CompactNavIconName =
  | "home"
  | "account"
  | "topics"
  | "thesis"
  | "requests"
  | "registrar"
  | "settings";

const NAV_ICONS: Record<CompactNavIconName, IconName> = {
  home: "home",
  account: "account",
  topics: "topics",
  thesis: "thesis",
  requests: "requests",
  registrar: "registrar",
  settings: "settings",
};

export function CompactNavIcon({ name }: { name: CompactNavIconName }) {
  return <Icon name={NAV_ICONS[name]} size="md" />;
}
