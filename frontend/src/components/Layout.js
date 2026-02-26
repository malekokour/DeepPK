import { Link, useLocation } from "react-router-dom";
import { useAuth } from "@/contexts/AuthContext";
import { ThemeToggle } from "@/components/ThemeToggle";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";
import { Separator } from "@/components/ui/separator";
import { LayoutDashboard, LogOut, Menu, FlaskConical } from "lucide-react";

function NavItem({ to, icon: Icon, label, active }) {
  return (
    <Link
      to={to}
      data-testid={`nav-${label.toLowerCase()}`}
      className={`flex items-center gap-3 px-3 py-2 rounded-md text-sm transition-colors ${
        active
          ? "bg-accent text-accent-foreground font-medium"
          : "text-muted-foreground hover:text-foreground hover:bg-accent/50"
      }`}
    >
      <Icon className="h-4 w-4 shrink-0" />
      {label}
    </Link>
  );
}

function SidebarContent() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const isProjects = location.pathname === "/" || location.pathname.startsWith("/projects");

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center gap-2 h-14 px-4">
        <FlaskConical className="h-5 w-5 text-primary" />
        <span className="text-lg font-bold tracking-tight" style={{ fontFamily: "Outfit, sans-serif" }}>
          Deep<span className="text-primary">PK</span>
        </span>
      </div>
      <Separator />
      <nav className="flex-1 px-3 py-4 space-y-1">
        <NavItem to="/" icon={LayoutDashboard} label="Projects" active={isProjects} />
      </nav>
      <Separator />
      <div className="p-3">
        <div className="flex items-center gap-3 px-2 py-2">
          <Avatar className="h-8 w-8">
            <AvatarFallback className="text-xs bg-primary/10 text-primary">
              {user?.name?.[0]?.toUpperCase() || "U"}
            </AvatarFallback>
          </Avatar>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium truncate">{user?.name}</p>
            <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={logout}
            data-testid="logout-button"
            className="h-8 w-8 shrink-0"
          >
            <LogOut className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}

export default function Layout({ children, title }) {
  return (
    <div className="min-h-screen bg-background">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-60 md:flex-col md:fixed md:inset-y-0 border-r bg-card z-30">
        <SidebarContent />
      </aside>

      {/* Main area */}
      <div className="md:pl-60">
        {/* Header */}
        <header className="sticky top-0 z-20 h-14 border-b bg-background/80 backdrop-blur-sm flex items-center px-4 md:px-6 gap-4">
          {/* Mobile menu */}
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon" className="md:hidden h-8 w-8" data-testid="mobile-menu">
                <Menu className="h-4 w-4" />
              </Button>
            </SheetTrigger>
            <SheetContent side="left" className="w-60 p-0">
              <SidebarContent />
            </SheetContent>
          </Sheet>

          {title && <h2 className="text-sm font-medium truncate">{title}</h2>}
          <div className="flex-1" />
          <ThemeToggle />
        </header>

        {/* Content */}
        <main className="p-4 md:p-6 max-w-[1600px] mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
