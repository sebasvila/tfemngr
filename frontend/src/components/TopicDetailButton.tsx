import { Icon } from "./Icon";

export function TopicDetailButton({
  label,
  tooltip,
  onClick,
}: {
  label: string;
  tooltip: string;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className="icon-action icon-action--dense"
      aria-haspopup="dialog"
      aria-label={label}
      title={tooltip}
      onClick={onClick}
    >
      <Icon name="topicDetail" />
    </button>
  );
}
