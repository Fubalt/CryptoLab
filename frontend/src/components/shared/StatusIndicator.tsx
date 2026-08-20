/**
 * StatusIndicator — Indicateur de statut coloré.
 */

type StatusType = "ok" | "warning" | "error" | "running" | "idle" | "paper";

const STATUS_CONFIG: Record<
  StatusType,
  { color: string; label: string; pulse: boolean }
> = {
  ok: { color: "bg-[#00d68f]", label: "OK", pulse: false },
  warning: { color: "bg-[#ffb347]", label: "Attention", pulse: true },
  error: { color: "bg-[#ff4d4d]", label: "Erreur", pulse: false },
  running: { color: "bg-[#7c6af7]", label: "En cours", pulse: true },
  idle: { color: "bg-[#5a5a78]", label: "Inactif", pulse: false },
  paper: { color: "bg-[#7c6af7]", label: "Paper", pulse: true },
};

interface StatusIndicatorProps {
  status: StatusType;
  label?: string;
  showLabel?: boolean;
  size?: "sm" | "md";
}

export function StatusIndicator({
  status,
  label,
  showLabel = true,
  size = "sm",
}: StatusIndicatorProps) {
  const config = STATUS_CONFIG[status];
  const dotSize = size === "sm" ? "h-2 w-2" : "h-2.5 w-2.5";

  return (
    <div className="flex items-center gap-1.5" data-testid="status-indicator">
      <span
        className={`inline-block rounded-full ${dotSize} ${config.color} ${
          config.pulse ? "animate-pulse" : ""
        }`}
        aria-hidden="true"
      />
      {showLabel && (
        <span className="text-xs text-[#9898b0]">{label ?? config.label}</span>
      )}
    </div>
  );
}
