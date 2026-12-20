import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api/servicios.js";
import Bandeja from "./componentes/Bandeja.jsx";
import Girador from "./componentes/Girador.jsx";
import { useDatos } from "./ganchos.js";
import Administrador from "./vistas/Administrador.jsx";
import Propietario from "./vistas/Propietario.jsx";

const MEDIO_GIRO = 320;
// El rol y la unidad quedan en la dirección: cada dispositivo conserva los suyos al recargar.
const inicial = new URLSearchParams(location.search);

function porProyecto(propietarios) {
  const grupos = new Map();
  for (const p of propietarios) grupos.set(p.proyecto, [...(grupos.get(p.proyecto) ?? []), p]);
  return [...grupos];
}

export default function App() {
  const [rol, setRol] = useState(inicial.get("vista") === "administrador" ? "administrador" : "propietario");
  const [fase, setFase] = useState("");
  const [giro, setGiro] = useState(0);
  const [elegido, setElegido] = useState(Number(inicial.get("unidad")) || null);
  const [destino, setDestino] = useState(null);
  const [navegacion, setNavegacion] = useState(null);
  const temporizador = useRef();

  const inicio = useDatos(async () => {
    const [propietarios, catalogo, salud] = await Promise.all([api.propietarios(), api.catalogo(), api.salud()]);
    return { propietarios, catalogo, salud };
  }, []);
  const propietarios = inicio.datos?.propietarios ?? [];
  const actual = propietarios.find((p) => p.id === elegido) ?? propietarios.find((p) => p.fallas === 0) ?? propietarios[0];
  const esAdmin = rol === "administrador";
  useEffect(() => {
    if (!actual) return;
    const direccion = new URL(location.href);
    direccion.searchParams.set("vista", rol);
    direccion.searchParams.set("unidad", actual.id);
    history.replaceState(null, "", direccion);
  }, [rol, actual]);

  const destinatario = esAdmin ? null : actual?.id;

  const bandeja = useDatos(
    async () => (inicio.datos ? { de: destinatario, avisos: await api.notificaciones(destinatario) } : null),
    [destinatario, Boolean(inicio.datos)],
    1000,
  );
  // Al cambiar de rol, los avisos del rol anterior no deben mostrarse.
  const avisos = bandeja.datos && bandeja.datos.de === destinatario ? bandeja.datos.avisos : null;

  useEffect(() => () => clearTimeout(temporizador.current), []);

  const cambiar = () => {
    if (fase) return;
    window.scrollTo({ top: 0 });
    setGiro((g) => g + 360);
    setFase("sale");
    temporizador.current = setTimeout(() => {
      setRol(esAdmin ? "propietario" : "administrador");
      setDestino(null);
      setFase("entra");
      temporizador.current = setTimeout(() => setFase(""), MEDIO_GIRO);
    }, MEDIO_GIRO);
  };

  const abrir = useCallback(
    (aviso) => {
      if (!aviso.leida) api.leerNotificacion(aviso.id).then(bandeja.recargar, () => {});
      setDestino({ falla: aviso.falla_id, permiso: aviso.permiso_id, vez: Date.now() });
    },
    [bandeja.recargar],
  );

  return (
    <div className={`app app-${rol}`}>
      <header className="barra">
        <div className="sesion">
          <span className="sesion-rol">{esAdmin ? "Administrador" : "Propietario"}</span>
          {esAdmin ? (
            <span className="sesion-nombre">Inmobiliaria Demo SpA</span>
          ) : (
            <select aria-label="Unidad desde la que actúas" value={actual?.id ?? ""} onChange={(e) => setElegido(Number(e.target.value))}>
              {porProyecto(propietarios).map(([proyecto, unidades]) => (
                <optgroup key={proyecto} label={proyecto}>
                  {unidades.map((p) => (
                    <option key={p.id} value={p.id}>{`${p.nombre}, ${p.unidad}`}</option>
                  ))}
                </optgroup>
              ))}
            </select>
          )}
        </div>
        <div className="navegacion" ref={setNavegacion} />
        <Bandeja key={rol + destinatario} avisos={avisos} alAbrir={abrir} conAvisos={!fase} />
        <span className="marca">BrickIA</span>
      </header>

      <div className="contenido">
        {inicio.error && (
          <p className="aviso-error" role="alert">
            {inicio.error} <button className="enlace" onClick={inicio.recargar}>Reintentar</button>
          </p>
        )}
        {inicio.datos && !inicio.datos.salud.ia_configurada && esAdmin && (
          <p className="aviso-ia">El agente no tiene clave de Gemini. Las solicitudes llegan sin análisis y se clasifican a mano.</p>
        )}

        <main className={`rueda ${fase && `rueda-${fase}`}`}>
          {inicio.datos &&
            (esAdmin ? (
              <Administrador catalogo={inicio.datos.catalogo} version={avisos?.[0]?.id} destino={destino} navegacion={navegacion} />
            ) : (
              <Propietario key={actual.id} propietario={actual} catalogo={inicio.datos.catalogo} version={avisos?.[0]?.id} destino={destino} />
            ))}
        </main>
      </div>
      <Girador giro={giro} alGirar={cambiar} hacia={esAdmin ? "propietario" : "administrador"} />
    </div>
  );
}
