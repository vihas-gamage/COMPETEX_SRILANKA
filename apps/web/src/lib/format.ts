export function formatPrize(amount: number | string | null | undefined, currency = "LKR", summary?: string | null): string {
  if (amount !== null && amount !== undefined && Number(amount) > 0) {
    const num = Number(amount);
    const formatted = new Intl.NumberFormat("en-LK", { maximumFractionDigits: 0 }).format(num);
    if (currency === "LKR") return `Rs. ${formatted}`;
    return `${currency} ${formatted}`;
  }
  if (summary && summary.trim() && !/not announced/i.test(summary)) {
    return summary.length > 52 ? `${summary.slice(0, 49)}…` : summary;
  }
  return "Prizes TBA";
}

export function formatTimeRemaining(seconds: number | null | undefined, isOpen: boolean): string {
  if (!isOpen) return "Closed";
  if (seconds === null || seconds === undefined) return "Date TBA";
  if (seconds <= 0) return "Closed";

  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const mins = Math.floor((seconds % 3600) / 60);

  if (days >= 14) return `${days}d left`;
  if (days >= 1) return `${days}d ${hours}h left`;
  if (hours >= 1) return `${hours}h ${mins}m left`;
  return `${Math.max(1, mins)}m left`;
}

export function formatColomboDate(iso: string | null | undefined, precision = "day"): string {
  if (!iso || precision === "unknown") return "Not announced";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "Not announced";
  if (precision === "month") {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Colombo",
      month: "short",
      year: "numeric",
    }).format(d);
  }
  if (precision === "day") {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Colombo",
      day: "2-digit",
      month: "short",
      year: "numeric",
    }).format(d);
  }
  return (
    new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Colombo",
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(d) + " SLST"
  );
}

export function formatRelativeMinutes(iso: string | null | undefined): string {
  if (!iso) return "recently";
  const diffMs = Date.now() - new Date(iso).getTime();
  const mins = Math.max(0, Math.floor(diffMs / 60000));
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export function getOrganiserMonogram(name: string): string {
  const words = name
    .replace(/[^A-Za-z0-9\s]/g, " ")
    .split(/\s+/)
    .filter((w) => w.length > 0 && !["of", "the", "and", "for", "in", "sri", "lanka"].includes(w.toLowerCase()));
  if (words.length >= 2) return `${words[0][0]}${words[1][0]}`.toUpperCase();
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return "CX";
}

export const EDUCATION_LEVEL_LABELS: Record<string, string> = {
  school: "School",
  ol: "O/L",
  al: "A/L",
  diploma: "Diploma",
  undergraduate: "Undergrad",
  postgraduate: "Postgrad",
  graduate: "Graduate",
  professional: "Professional",
  open: "Open to All",
};

export function getGoogleCalendarUrl(title: string, deadlineIso: string | null | undefined, details: string, location?: string | null): string {
  const start = deadlineIso ? new Date(deadlineIso) : new Date();
  const end = new Date(start.getTime() + 3600 * 1000);
  const fmt = (d: Date) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: `Deadline: ${title}`,
    dates: `${fmt(start)}/${fmt(end)}`,
    details,
    location: location || "Sri Lanka",
    ctz: "Asia/Colombo",
  });
  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

export function getWhatsAppShareUrl(title: string, deadlineDisplay: string, url: string): string {
  const text = `${title}\nDeadline: ${deadlineDisplay} (Sri Lanka)\nDetails & official registration on COMPETEX:\n${url}`;
  return `https://wa.me/?text=${encodeURIComponent(text)}`;
}
