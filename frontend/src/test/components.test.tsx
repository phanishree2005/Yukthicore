import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { YuktiLogo } from "@/components/common/YuktiLogo";
import { Navbar } from "@/components/common/Navbar";

vi.mock("next/navigation", () => ({
  usePathname: () => "/workspace",
}));

vi.mock("@/services/api", () => ({
  api: {
    health: vi.fn().mockResolvedValue({ status: "ok" }),
  },
}));

describe("YUKTICORE UI Components", () => {
  it("renders YuktiLogo with accessible label", () => {
    render(<YuktiLogo size={32} />);
    expect(screen.getByLabelText("YUKTICORE Logo")).toBeInTheDocument();
  });

  it("renders Navbar links and brand tagline", async () => {
    render(<Navbar />);
    expect(screen.getByText(/Think Smarter\. Code Better\./i)).toBeInTheDocument();
    expect(screen.getByText("Workspace")).toBeInTheDocument();
    expect(screen.getByText("Compiler")).toBeInTheDocument();
    expect(screen.getByText("GPU")).toBeInTheDocument();
    expect(screen.getByText("Benchmarks")).toBeInTheDocument();
    expect(screen.getByText("Settings")).toBeInTheDocument();
    expect(await screen.findByText("Engine Online")).toBeInTheDocument();
  });
});
