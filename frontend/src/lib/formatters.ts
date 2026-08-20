/**
 * Utilitaires de formatage centralisés pour CryptoLab.
 *
 * Règles :
 * - Les valeurs nulles ou indéfinies retournent systématiquement "—".
 * - Les dates sont explicitement horodatées en UTC.
 * - Formatage financier clair et homogène sans NaN ni crash.
 */

export function formatCurrency(
  value: number | null | undefined,
  currency: string = "USDT",
  decimals: number = 2
): string {
  if (value === null || value === undefined || isNaN(value)) {
    return "—";
  }
  const formatted = new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
  return `${formatted} ${currency}`;
}

export function formatPrice(value: number | null | undefined): string {
  if (value === null || value === undefined || isNaN(value)) {
    return "—";
  }
  const decimals = Math.abs(value) < 1 ? 6 : Math.abs(value) < 100 ? 4 : 2;
  const formatted = new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: decimals,
  }).format(value);
  return `${formatted} USDT`;
}

export function formatPct(
  value: number | null | undefined,
  decimals: number = 2,
  includeSign: boolean = false
): string {
  if (value === null || value === undefined || isNaN(value)) {
    return "—";
  }
  const pctValue = value * 100;
  const formatted = new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(pctValue);

  if (includeSign && pctValue > 0) {
    return `+${formatted}%`;
  }
  return `${formatted}%`;
}

export const formatPercent = formatPct;

export function formatQuantity(value: number | null | undefined): string {
  if (value === null || value === undefined || isNaN(value)) {
    return "—";
  }
  const decimals = Math.abs(value) < 0.01 ? 6 : Math.abs(value) < 1 ? 4 : 2;
  return new Intl.NumberFormat("fr-FR", {
    minimumFractionDigits: 0,
    maximumFractionDigits: decimals,
  }).format(value);
}

export function formatDateUTC(
  isoDateString: string | null | undefined,
  includeTime: boolean = true
): string {
  if (!isoDateString) {
    return "—";
  }
  try {
    const date = new Date(isoDateString);
    if (isNaN(date.getTime())) {
      return "—";
    }

    const year = date.getUTCFullYear();
    const month = String(date.getUTCMonth() + 1).padStart(2, "0");
    const day = String(date.getUTCDate()).padStart(2, "0");

    if (!includeTime) {
      return `${year}-${month}-${day} UTC`;
    }

    const hours = String(date.getUTCHours()).padStart(2, "0");
    const minutes = String(date.getUTCMinutes()).padStart(2, "0");
    const seconds = String(date.getUTCSeconds()).padStart(2, "0");

    return `${year}-${month}-${day} ${hours}:${minutes}:${seconds} UTC`;
  } catch {
    return "—";
  }
}
