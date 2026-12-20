import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api, urlFoto } from "../api/servicios.js";
import { Avance, Error, Riesgo } from "../componentes/Piezas.jsx";
import { contar, fecha } from "../formato.js";
import { useDatos } from "../ganchos.js";
import DetalleCaso from "./DetalleCaso.jsx";

const PESTANAS = { solicitudes: "Solicitudes", casos: "Casos", alertas: "Alertas" };
const esperaDecision = (f) => f.foto_pendiente || f.estado === "En diagnóstico";

export default function Administrador({ catalogo, version, destino, navegacion }) {
  const [pestana, setPestana] = useState("solicitudes");
  const [abierto, setAbierto] = useState(null);
  const [permiso, setPermiso] = useState("");
  const [orden, setOrden] = useState("fecha");
  const fallas = useDatos(() => api.fallas({ orden }), [orden, version], 5000);
  const permisos = useDatos(api.permisos, [version], 10000);

  useEffect(() => {
    if (!destino) return;
    if (destino.falla) {
      setPestana("solicitudes");
      setAbierto(destino.falla);
    } else {
      setPestana("alertas");
      setAbierto(null);
    }
  }, [destino]);

  const ir = (p) => {
    setPestana(p);
    setAbierto(null);
  };
  const verPermiso = (id) => {
    setPermiso(String(id));
    ir("casos");
  };
  const refrescar = () => Promise.all([fallas.recargar(), permisos.recargar()]);
  const pendientes = fallas.datos?.filter(esperaDecision) ?? [];
  const primera = pendientes[0]?.id;

  useEffect(() => {
    if (pestana === "solicitudes" && !abierto && primera) setAbierto(primera);
  }, [pestana, abierto, primera]);

  const detalle = abierto && <DetalleCaso key={abierto} id={abierto} catalogo={catalogo} version={version} alCambiar={refrescar} />;

  return (
    <div className="administrador">
      {/* La navegación vive en la barra, junto a la sesión. */}
      {navegacion &&
        createPortal(
          <nav className="pestanas" aria-label="Panel del administrador">
            {Object.entries(PESTANAS).map(([clave, nombre]) => (
              <button key={clave} aria-current={pestana === clave ? "page" : undefined} onClick={() => ir(clave)}>
                {nombre}
                {clave === "solicitudes" && pendientes.length > 0 && <span className="cuenta">{pendientes.length}</span>}
              </button>
            ))}
          </nav>,
          navegacion,
        )}
      {!abierto && <h1 className="titulo-vista">{PESTANAS[pestana]}</h1>}
      <Error>{fallas.error || permisos.error}</Error>

      {pestana === "solicitudes" && (
        <div className="solicitudes">
          <section className="cola" aria-label="Solicitudes por decidir">
            {fallas.datos && pendientes.length === 0 && (
              <p className="vacio">No hay solicitudes por decidir. Cuando un propietario envíe una foto, aparecerá aquí.</p>
            )}
            {pendientes.map((f) => (
              <button key={f.id} className="solicitud" aria-current={abierto === f.id || undefined} onClick={() => setAbierto(f.id)}>
                {f.foto_id ? <img src={urlFoto(f.foto_id)} alt="" /> : <span className="sin-foto" />}
                <span className="solicitud-texto">
                  <strong>{f.tipo ?? (f.analisis_estado === "en_curso" ? "Analizando la foto" : "Falla por clasificar")}</strong>
                  <span>{f.unidad}, {f.recinto}</span>
                  <span>{f.proyecto}</span>
                  <span className="etiquetas">
                    <Riesgo nivel={f.riesgo} />
                    {f.requiere_revision_manual && <span className="revision">Requiere revisión manual</span>}
                  </span>
                </span>
              </button>
            ))}
          </section>
          <section className="panel-detalle">
            {detalle}
          </section>
        </div>
      )}

      {pestana === "casos" &&
        (abierto ? (
          <>
            <button className="enlace volver" onClick={() => setAbierto(null)}>Volver a los casos</button>
            {detalle}
          </>
        ) : (
          <Casos {...{ permiso, setPermiso, orden, setOrden }} fallas={fallas.datos} permisos={permisos.datos} alAbrir={setAbierto} />
        ))}

      {pestana === "alertas" && <Alertas version={version} alVerPermiso={verPermiso} />}
    </div>
  );
}

function Casos({ fallas, permisos, permiso, setPermiso, orden, setOrden, alAbrir }) {
  if (!fallas || !permisos) return <p className="vacio">Cargando casos</p>;
  const visibles = permiso ? fallas.filter((f) => f.permiso_id === Number(permiso)) : fallas;
  const resumen = permisos.filter((p) => !permiso || p.id === Number(permiso));
  return (
    <section>
      <div className="filtros">
        <label className="campo">
          Permiso de edificación
          <select value={permiso} onChange={(e) => setPermiso(e.target.value)}>
            <option value="">Todos los permisos</option>
            {permisos.map((p) => <option key={p.id} value={p.id}>{p.numero}, {p.proyecto}</option>)}
          </select>
        </label>
        <label className="campo">
          Ordenar por
          <select value={orden} onChange={(e) => setOrden(e.target.value)}>
            <option value="fecha">Más recientes</option>
            <option value="rechazos">Más rechazos de servicio</option>
          </select>
        </label>
        <p className="total"><strong>{visibles.length}</strong> {visibles.length === 1 ? "caso" : "casos"} en total</p>
      </div>

      <div className="tabla-marco">
        <table>
          <thead><tr><th>Permiso</th><th>Fallas no resueltas</th><th>Propietarios afectados</th><th>Falla con más afectados</th></tr></thead>
          <tbody>
            {resumen.map((p) => (
              <tr key={p.id}>
                <td><button className="enlace" onClick={() => setPermiso(String(p.id))}>{p.proyecto}</button><small>{p.numero}, {p.comuna}</small></td>
                <td className="numero">{p.no_resueltas}</td>
                <td className="numero">{p.propietarios_afectados}</td>
                <td>
                  {p.mayor_falla ? (
                    <button className="enlace" onClick={() => alAbrir(p.mayor_falla.id)}>
                      {p.mayor_falla.tipo ?? p.mayor_falla.folio}, {contar(p.mayor_falla.afectados, "propietario")}
                    </button>
                  ) : "Ninguna"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="tabla-marco">
        <table className="tabla-casos">
          <thead><tr><th>Caso</th><th>Unidad</th><th>Estado</th><th>Riesgo</th><th>Rechazos</th><th>Plazo</th></tr></thead>
          <tbody>
            {visibles.map((f) => (
              <tr key={f.id} className={f.requiere_revision_manual ? "fila-revision" : ""}>
                <td>
                  <button className="enlace" onClick={() => alAbrir(f.id)}>{f.tipo ?? "Falla por clasificar"}</button>
                  <small>{f.folio}</small>
                  {f.requiere_revision_manual && <span className="revision">Requiere revisión manual</span>}
                </td>
                <td>{f.unidad}<small>{f.proyecto}</small></td>
                <td><Avance estado={f.estado} /></td>
                <td><Riesgo nivel={f.riesgo} /></td>
                <td className="numero">{f.rechazos_servicio}</td>
                <td>{fecha(f.plazo_solucion)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {visibles.length === 0 && <p className="vacio">Este permiso no tiene casos.</p>}
      </div>
    </section>
  );
}

function Alertas({ version, alVerPermiso }) {
  const [limite, setLimite] = useState(10);
  const { datos, error } = useDatos(() => api.alertas(limite), [limite, version]);
  if (!datos) return error ? <Error>{error}</Error> : <p className="vacio">Cargando alertas</p>;
  return (
    <section>
      <p className="bajada">
        Se genera una alerta cuando un permiso de edificación llega a 4 propietarios con fallas sin resolver, y otra al llegar a 6,
        el umbral de demanda colectiva de la Ley 20.443. Quedan en el historial aunque el número baje.
      </p>
      <Error>{error}</Error>
      <ul className="alertas">
        {datos.alertas.map((a) => (
          <li key={a.id} className={a.umbral === 6 ? "alerta-seis" : ""}>
            <span className="alerta-cifra">
              <strong>{a.propietarios_afectados}</strong>
              <span className="medidor" aria-hidden="true">
                {[1, 2, 3, 4, 5, 6].map((n) => <i key={n} className={n <= a.propietarios_afectados ? "lleno" : ""} />)}
              </span>
            </span>
            <div>
              <strong>{a.proyecto}, {a.comuna}</strong>
              <span>{a.umbral === 6 ? "Umbral de demanda colectiva alcanzado" : "Alerta preventiva desde 4 propietarios"}</span>
              <small>{a.permiso}. Generada el {fecha(a.creada_en)}.</small>
            </div>
            <Riesgo nivel={a.riesgo} />
            <button className="secundario" onClick={() => alVerPermiso(a.permiso_id)}>Ver casos</button>
          </li>
        ))}
      </ul>
      {datos.alertas.length < datos.total && (
        <button className="secundario mas" onClick={() => setLimite(limite + 10)}>
          Mostrar más ({datos.total - datos.alertas.length})
        </button>
      )}
    </section>
  );
}
