import { ArrowRight, CheckCircle2, ClipboardCheck, Eye, EyeOff, ShieldCheck, Sparkles } from "lucide-react";
import { useState } from "react";
import { USE_MOCKS } from "../../api/services.js";
import { useAuth } from "../../context/AuthContext.jsx";

const demoUsers = [
  { label: "Inspector", email: "inspector@brickia.demo", note: "Captura y verifica observaciones" },
  { label: "Postventa", email: "postventa@brickia.demo", note: "Gestiona plazos y departamentos" },
  { label: "Administrador", email: "admin@brickia.demo", note: "Vista ejecutiva del proyecto" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("inspector@brickia.demo");
  const [password, setPassword] = useState("BrickIA-Demo-2026!");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email.trim(), password);
    } catch (err) {
      setError(err.message || "No fue posible iniciar sesión.");
    } finally {
      setLoading(false);
    }
  }

  async function quickLogin(demo) {
    setEmail(demo.email);
    setPassword("BrickIA-Demo-2026!");
    setError("");
    setLoading(true);
    try {
      await login(demo.email, "BrickIA-Demo-2026!");
    } catch (err) {
      setError(err.message || "No fue posible iniciar sesión.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-canvas">
      <div className="mx-auto grid min-h-screen max-w-[1320px] lg:grid-cols-[1.05fr_.95fr]">
        <section className="relative hidden overflow-hidden bg-ink px-12 py-12 text-white lg:flex lg:flex-col lg:justify-between xl:px-16">
          <div className="absolute -right-36 -top-32 h-[460px] w-[460px] rounded-full border border-white/10" />
          <div className="absolute -right-20 -top-16 h-[330px] w-[330px] rounded-full border border-white/10" />
          <div className="absolute -bottom-48 -left-20 h-[480px] w-[480px] rounded-full bg-brand-700/40 blur-3xl" />
          <div className="relative z-10 flex items-center gap-3">
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-brand-500"><ClipboardCheck size={23} /></span>
            <span className="text-xl font-extrabold tracking-tight">BrickIA</span>
          </div>
          <div className="relative z-10 max-w-xl">
            <span className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-xs font-medium text-emerald-100">
              <Sparkles size={14} /> Calidad de entrega, con trazabilidad
            </span>
            <h1 className="text-5xl font-bold leading-[1.08] tracking-tight xl:text-[58px]">
              Cada detalle,<br />bajo control.
            </h1>
            <p className="mt-6 max-w-md text-base leading-7 text-slate-300">
              Observaciones de entrega y postventa conectadas con quienes las resuelven. La IA propone; tu equipo decide.
            </p>
            <div className="mt-10 space-y-4">
              {[
                "Evidencia antes y después en un solo lugar",
                "Seguimiento visible de plazos y responsables",
                "Cierre siempre aprobado por una persona",
              ].map((text) => (
                <div key={text} className="flex items-center gap-3 text-sm text-slate-200">
                  <CheckCircle2 size={18} className="text-emerald-300" /> {text}
                </div>
              ))}
            </div>
          </div>
          <div className="relative z-10 flex items-center justify-between text-xs text-slate-400">
            <span>Hack CChC 2026 · Track Calidad y Entrega</span>
            <span className="flex items-center gap-1.5"><ShieldCheck size={14} /> Acceso seguro</span>
          </div>
        </section>

        <section className="flex items-center justify-center px-5 py-10 sm:px-10">
          <div className="w-full max-w-[420px]">
            <div className="mb-9 lg:hidden">
              <div className="mb-6 flex items-center gap-3">
                <span className="grid h-10 w-10 place-items-center rounded-2xl bg-brand-600 text-white"><ClipboardCheck size={21} /></span>
                <span className="text-xl font-extrabold text-ink">Brick<span className="text-brand-600">IA</span></span>
              </div>
              <h1 className="text-3xl font-bold tracking-tight text-ink">Calidad, en cada entrega.</h1>
              <p className="mt-2 text-sm text-slate-500">La IA propone. Tu equipo decide.</p>
            </div>
            <div className="mb-8">
              <p className="text-sm font-semibold uppercase tracking-[.13em] text-brand-600">Bienvenido de vuelta</p>
              <h2 className="mt-2 text-3xl font-bold tracking-tight text-ink">Inicia sesión</h2>
              <p className="mt-2 text-sm text-slate-500">Ingresa a tu espacio de calidad y postventa.</p>
            </div>

            <form onSubmit={submit} className="space-y-5">
              <label className="field-label">
                Correo electrónico
                <input className="input-control mt-2" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} />
              </label>
              <label className="field-label">
                Contraseña
                <span className="relative mt-2 block">
                  <input className="input-control pr-12" type={showPassword ? "text" : "password"} autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
                  <button type="button" className="absolute inset-y-0 right-0 grid w-11 place-items-center text-slate-400 hover:text-ink" onClick={() => setShowPassword((show) => !show)} aria-label={showPassword ? "Ocultar contraseña" : "Mostrar contraseña"}>
                    {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </span>
              </label>
              {error && <p role="alert" className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
              <button className="primary-button w-full justify-center py-3.5" disabled={loading}>
                {loading ? "Ingresando…" : <>Entrar a BrickIA <ArrowRight size={17} /></>}
              </button>
            </form>

            {USE_MOCKS && (
              <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-4">
                <div className="mb-3 flex items-center justify-between">
                  <p className="text-sm font-bold text-ink">Acceso rápido · Demo</p>
                  <span className="rounded-full bg-amber-50 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-amber-700">Modo mock</span>
                </div>
                <div className="space-y-1.5">
                  {demoUsers.map((demo) => (
                    <button
                      key={demo.email}
                      type="button"
                      onClick={() => quickLogin(demo)}
                      disabled={loading}
                      className="flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left hover:bg-slate-50"
                    >
                      <span>
                        <span className="block text-sm font-semibold text-slate-800">{demo.label}</span>
                        <span className="block text-xs text-slate-500">{demo.note}</span>
                      </span>
                      <ArrowRight size={15} className="text-slate-400" />
                    </button>
                  ))}
                </div>
                <p className="mt-3 border-t border-slate-100 pt-3 text-xs text-slate-500">
                  Clave demo: <span className="font-semibold text-slate-700">BrickIA-Demo-2026!</span>
                </p>
              </div>
            )}
            <p className="mt-8 text-center text-xs text-slate-400">BrickIA · Edificio Demo Sur · Santiago, Chile</p>
          </div>
        </section>
      </div>
    </main>
  );
}
