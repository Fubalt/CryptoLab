import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/** Utilitaire pour fusionner les classes Tailwind conditionnellement. */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

/**
 * Formate un nombre en devise USDT fictive.
 * @example formatUsdt(10000.5) => "10 000,50 USDT"
 */
export function formatUsdt(value: number, decimals = 2): string {
  return (
    new Intl.NumberFormat("fr-CA", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(value) + " USDT"
  );
}

/**
 * Formate un pourcentage avec signe.
 * @example formatPct(0.0523) => "+5,23%"
 */
export function formatPct(value: number, decimals = 2): string {
  const formatted = new Intl.NumberFormat("fr-CA", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    signDisplay: "always",
  }).format(value * 100);
  return `${formatted}%`;
}

/**
 * Retourne la classe de couleur CSS selon qu'une valeur est positive ou négative.
 */
export function colorForValue(value: number): string {
  if (value > 0) return "text-[#00d68f]";
  if (value < 0) return "text-[#ff4d4d]";
  return "text-[#9898b0]";
}

/**
 * Formate une date ISO en date lisible.
 * @example formatDate("2024-01-15T10:30:00Z") => "15 janv. 2024, 10:30"
 */
export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("fr-CA", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(iso));
}

/**
 * Tronque un texte long.
 */
export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength - 3) + "...";
}
