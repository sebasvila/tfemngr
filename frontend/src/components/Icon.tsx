import { ICONS, type IconName, type IconSize } from "./iconRegistry";

export function Icon({
  name,
  size = "sm",
  className,
}: {
  name: IconName;
  size?: IconSize;
  className?: string;
}) {
  const Glyph = ICONS[name];
  return (
    <Glyph
      aria-hidden="true"
      focusable="false"
      data-icon={name}
      className={`icon icon--${size}${className ? ` ${className}` : ""}`}
    />
  );
}
