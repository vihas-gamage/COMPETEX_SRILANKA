import React from "react";
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { DeadlineRing } from "@/components/ui/DeadlineRing";
import { VerificationBadge } from "@/components/ui/VerificationBadge";
import { formatPrize, formatTimeRemaining, getOrganiserMonogram } from "@/lib/format";
import { getI18nCoverageReport } from "@/i18n/messages";

describe("COMPETEX UI & Formatting Unit Tests", () => {
  it("formats Sri Lankan LKR prizes cleanly and handles missing prizes honestly", () => {
    expect(formatPrize(250000, "LKR")).toBe("Rs. 250,000");
    expect(formatPrize(1000, "USD")).toBe("USD 1,000");
    expect(formatPrize(null, "LKR", "Not announced")).toBe("Prizes TBA");
    expect(formatPrize(null, "LKR", null)).toBe("Prizes TBA");
  });

  it("never displays expired deadline as open in DeadlineRing", () => {
    render(
      <DeadlineRing
        urgency="closed"
        secondsRemaining={0}
        isOpen={false}
        deadlineDisplay="by 08 Mar 2026"
      />,
    );
    const status = screen.getByRole("status");
    expect(status).toHaveAttribute("aria-label", expect.stringContaining("Registration closed"));
    expect(screen.getByText("Closed")).toBeInTheDocument();
  });

  it("displays critical urgency countdown accurately without fabricating clock time", () => {
    expect(formatTimeRemaining(3 * 86400 + 4 * 3600, true)).toBe("3d 4h left");
    expect(formatTimeRemaining(0, false)).toBe("Closed");
    expect(getOrganiserMonogram("Institute of Chemistry Ceylon")).toBe("IC");
  });

  it("renders accessible verification badge tooltip and label", () => {
    render(<VerificationBadge status="source_confirmed" />);
    expect(screen.getByText("Source Confirmed")).toBeInTheDocument();
  });

  it("maintains full trilingual i18n coverage report across EN, SI, TA", () => {
    const cov = getI18nCoverageReport();
    expect(cov.en.percent).toBe(100);
    expect(cov.si.percent).toBe(100);
    expect(cov.ta.percent).toBe(100);
  });
});
