import { Building2, ClipboardList, LayoutDashboard, LogOut, Menu, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";

const roleNames = {
  administrador: "Administrador",
  inspector: "Inspector",
  postventa: "Postventa",
};

export default function Navbar({ page, onNavigate }) {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const links = [
    ...(user?.rol === "inspector" ? [{ id: "plano", label: "Plano", icon: Building2 }] : []),
    { id: "panel", label: user?.rol === "inspector" ? "Revisiones" : "Panel", icon: LayoutDashboard },
    { id: "observaciones", label: "Observaciones", icon: ClipboardList },
  ];

  const navigate = (id) => {
    onNavigate(id);
    setMenuOpen(false);
  };

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-[68px] max-w-[1440px] items-center justify-between px-4 sm:px-7">
          <button onClick={() => navigate(links[0].id)} className="flex items-center gap-3 text-left" aria-label="Ir al inicio">
            <span className="grid h-10 w-10 place-items-center rounded-2xl bg-brand-600 text-white shadow-sm">
              <Building2 size={21} />
            </span>
            <span>
              <span className="block text-lg font-extrabold tracking-tight text-ink">Brick<span className="text-brand-600">IA</span></span>
              <span className="hidden text-[10px] font-semibold uppercase tracking-[.14em] text-slate-400 sm:block">Calidad · Entrega · Postventa</span>
            </span>
          </button>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Navegación principal">
            {links.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => navigate(id)}
                className={`nav-link ${page === id ? "nav-link-active" : ""}`}
              >
                <Icon size={16} /> {label}
              </button>
            ))}
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            <div className="text-right">
              <p className="text-sm font-semibold text-ink">{user?.nombre}</p>
              <p className="text-xs text-slate-500">{roleNames[user?.rol] || user?.rol}</p>
            </div>
            <span className="grid h-9 w-9 place-items-center rounded-full bg-brand-50 text-sm font-bold text-brand-700">
              {user?.nombre?.slice(0, 1) || "B"}
            </span>
            <button onClick={logout} className="icon-button" aria-label="Cerrar sesión" title="Cerrar sesión">
              <LogOut size={17} />
            </button>
          </div>

          <button className="icon-button md:hidden" onClick={() => setMenuOpen((open) => !open)} aria-label="Abrir menú">
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
        {menuOpen && (
          <div className="border-t border-slate-100 bg-white px-4 py-3 md:hidden">
            <p className="mb-2 text-sm font-semibold text-ink">{user?.nombre} · {roleNames[user?.rol] || user?.rol}</p>
            {links.map(({ id, label, icon: Icon }) => (
              <button key={id} onClick={() => navigate(id)} className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium text-slate-700 hover:bg-slate-50">
                <Icon size={17} /> {label}
              </button>
            ))}
            <button onClick={logout} className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium text-rose-700 hover:bg-rose-50">
              <LogOut size={17} /> Cerrar sesión
            </button>
          </div>
        )}
      </header>

      <nav className="mobile-bottom-nav md:hidden" aria-label="Navegación móvil">
        {links.map(({ id, label, icon: Icon }) => (
          <button key={id} onClick={() => navigate(id)} className={page === id ? "mobile-nav-item active" : "mobile-nav-item"}>
            <Icon size={19} />
            <span>{label}</span>
          </button>
        ))}
      </nav>
    </>
  );
}
