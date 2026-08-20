import React from "react";

interface EmptyStateProps {
  title: string;
  description: string;
  actionText?: string;
  onAction?: () => void;
  icon?: string;
}

export function EmptyState({
  title,
  description,
  actionText,
  onAction,
  icon = "💼",
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-[#2a2a3d] bg-[#12121c] p-10 text-center">
      <span className="text-3xl" aria-hidden="true">
        {icon}
      </span>
      <div className="space-y-1">
        <h3 className="text-sm font-semibold text-white">{title}</h3>
        <p className="max-w-md text-xs text-[#9898b0]">{description}</p>
      </div>
      {actionText && onAction && (
        <button
          onClick={onAction}
          className="mt-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow transition-all hover:bg-indigo-500 active:scale-95"
        >
          {actionText}
        </button>
      )}
    </div>
  );
}
