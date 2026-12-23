"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { YuktiLogo } from "./YuktiLogo";
import { api } from "@/services/api";
import {
  Code2,
  Cpu,
  Gauge,
  History,
  LayoutDashboard,
  Settings,
  TerminalSquare,
} from "lucide-react";

const NAV_ITEMS = [
  { href: "/workspace", label: "Workspace", icon: Code2 },
  { href: "/compiler", label: "Compiler", icon: TerminalSquare },
  { href: "/gpu", label: "GPU", icon: Cpu },
  { href: "/benchmarks", label: "Benchmarks", icon: Gauge },
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function Navbar() {
  const pathname = usePathname();
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    api
      .health()
      .then(() => {
        if (active) setBackendOnline(true);
      })
      .catch(() => {
        if (active) setBackendOnline(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-40 border-b border-[#222A35] bg-[#090B0E]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <YuktiLogo size={28} />
          <div className="flex flex-col leading-none">
            <span className="text-sm font-semibold tracking-wider text-[#EEF2F6]">
              YUKTI<span className="text-[#34D399]">CORE</span>
            </span>
            <span className="text-[10px] text-[#94A3B8]">
              Think Smarter. Code Better.
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(item.href + "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "bg-[#059669]/20 text-[#34D399] border border-[#059669]/40"
                    : "text-[#94A3B8] hover:text-[#EEF2F6] hover:bg-[#161C24]"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-3">
          <div
            className="flex items-center gap-1.5 rounded-full border border-[#222A35] bg-[#10141A] px-2.5 py-1 text-[11px] text-[#94A3B8]"
            title="FastAPI Backend Status"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                backendOnline === true
                  ? "bg-[#34D399]"
                  : backendOnline === false
                  ? "bg-rose-500"
                  : "bg-amber-400"
              }`}
            />
            <span>
              {backendOnline === true
                ? "Engine Online"
                : backendOnline === false
                ? "Engine Offline"
                : "Checking..."}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
