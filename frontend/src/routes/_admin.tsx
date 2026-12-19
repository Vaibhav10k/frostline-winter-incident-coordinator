import { createFileRoute, Link, Outlet } from "@tanstack/react-router";
import { ClipboardList, LayoutDashboard, ListFilter, PenSquare } from "lucide-react";

import { Logo } from "@/components/frostline/Logo";
import { MockBanner } from "@/components/frostline/MockBanner";

export const Route = createFileRoute("/_admin")({
  component: AdminLayout,
});

const NAV = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/incidents", label: "Incidents", icon: ListFilter },
  { to: "/assignments", label: "Assignments", icon: ClipboardList },
] as const;

function AdminLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <MockBanner />
      <div className="flex flex-1">
        <aside className="hidden w-60 shrink-0 flex-col bg-sidebar px-3 py-5 text-sidebar-foreground lg:flex">
          <Link to="/dashboard" className="px-2">
            <Logo tone="light" />
          </Link>
          <p className="mt-1 px-2 text-xs opacity-60">Campus operations</p>
          <nav aria-label="Main" className="mt-8 flex flex-col gap-1">
            {NAV.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className="flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
                activeProps={{ className: "bg-sidebar-accent text-sidebar-accent-foreground" }}
              >
                <item.icon className="size-4 shrink-0" />
                {item.label}
              </Link>
            ))}
          </nav>
          <Link
            to="/"
            className="mt-auto flex items-center gap-3 rounded-md border border-sidebar-border px-3 py-2 text-sm font-medium transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
          >
            <PenSquare className="size-4 shrink-0" />
            Public report form
          </Link>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-border bg-card px-4 py-3 lg:hidden">
            <Link to="/dashboard">
              <Logo />
            </Link>
            <Link to="/" className="text-sm font-medium text-primary">
              Report form
            </Link>
          </header>
          <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 pb-24 sm:px-6 lg:px-8 lg:py-8 lg:pb-8">
            <Outlet />
          </main>
        </div>
      </div>

      <nav
        aria-label="Main"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-3 border-t border-border bg-card lg:hidden"
      >
        {NAV.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className="flex flex-col items-center gap-1 py-2.5 text-xs font-medium text-muted-foreground"
            activeProps={{ className: "text-primary" }}
          >
            <item.icon className="size-5" />
            {item.label}
          </Link>
        ))}
      </nav>
    </div>
  );
}
