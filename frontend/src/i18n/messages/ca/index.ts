import { shell } from "./shell";
import { identity } from "./identity";
import { tfe } from "./tfe";
import { foundation } from "./foundation";
import { p27 } from "./p27";
import { p33 } from "./p33";
import { p35 } from "./p35";

export const catalan = {
  ...shell,
  ...identity,
  ...tfe,
  ...foundation,
  ...p27,
  ...p33,
  ...p35,
} as const;
