import { useEffect, useRef, useState } from "react";
import { api, urlFoto } from "../api/servicios.js";
import { Avance, CampoFoto, Error } from "../componentes/Piezas.jsx";
import { fecha, fechaHora } from "../formato.js";
import { useAccion, useDatos } from "../ganchos.js";

const REVISAR = {
  Cerámicas: [
    "Golpea suave cada pieza con los nudillos. Si suena hueca, está despegada.",
    "Mira las juntas: no deben tener grietas ni material faltante.",
    "Busca manchas oscuras o moho, sobre todo cerca del agua.",
    "Pasa la mano entre piezas. No deberías sentir resaltos.",
  ],
  Puertas: [
    "Ábrela y ciérrala. No debe rozar el marco ni el piso.",
    "Revisa que las bisagras estén firmes y la cerradura trabe.",
    "Mira la hoja de canto: no debe estar curva ni hinchada.",
    "Busca grietas entre el marco y el muro.",
  ],
};

export default function Propietario({ propietario, catalogo, version, destino }) {
  const casos = useDatos(() => api.fallas({ propietario: propietario.id }), [propietario.id, version], 5000);
  const [recinto, setRecinto] = useState(catalogo.recintos[0]);
  const [foto, setFoto] = useState(null);
  const [descripcion, setDescripcion] = useState("");
  const [enviada, setEnviada] = useState(false);
  const envio = useAccion();

  const enviar = (e) => {
    e.preventDefault();
    envio.ejecutar(async () => {
      await api.reportar(propietario.id, { foto, recinto, descripcion });
      setFoto(null);
      setDescripcion("");
      setEnviada(true);
      casos.recargar();
    });
  };

  return (
    <div className="propietario">
      <section>
        <h1>Revisa tu {propietario.unidad.toLowerCase()}</h1>
        <p className="bajada">Elige un recinto, revisa los puntos y envía una foto de cada falla que encuentres.</p>

        <div className="muro" role="radiogroup" aria-label="Recinto">
          {catalogo.recintos.map((r) => (
            <label key={r}>
              <input type="radio" name="recinto" checked={r === recinto} onChange={() => setRecinto(r)} />
              <span>{r}</span>
            </label>
          ))}
        </div>

        <div className="guia">
          {Object.entries(REVISAR).map(([titulo, puntos]) => (
            <div key={titulo}>
              <h2>{titulo}</h2>
              <ul>{puntos.map((p) => <li key={p}>{p}</li>)}</ul>
            </div>
          ))}
        </div>
      </section>

      <form className="reporte" onSubmit={enviar}>
        <h2>Reportar una falla en {recinto.toLowerCase()}</h2>
        <CampoFoto foto={foto} alElegir={(f) => { setFoto(f); setEnviada(false); }} texto="Tomar o elegir una foto" />
        <label className="campo">
          Qué notaste (opcional)
          <textarea rows="2" maxLength="1000" value={descripcion} onChange={(e) => setDescripcion(e.target.value)} />
        </label>
        <button className="principal" disabled={!foto || envio.ocupado}>{envio.ocupado ? "Enviando foto" : "Enviar foto"}</button>
        <Error>{envio.error}</Error>
        {enviada && <p className="exito" role="status">Foto enviada. El administrador la recibirá en unos segundos.</p>}
      </form>

      <section className="mis-casos">
        <h2>Mis casos</h2>
        <Error>{casos.error}</Error>
        {casos.datos?.length === 0 && <p className="vacio">Aún no reportas fallas en tu unidad.</p>}
        {casos.datos?.map((c) => (
          <Caso key={c.id} caso={c} alCambiar={casos.recargar} destacado={destino?.falla === c.id ? destino.vez : null} />
        ))}
      </section>
    </div>
  );
}

function Caso({ caso, alCambiar, destacado }) {
  const [foto, setFoto] = useState(null);
  const [comentario, setComentario] = useState("");
  const [abierto, setAbierto] = useState(false);
  const detalle = useDatos(() => (abierto ? api.falla(caso.id) : Promise.resolve(null)), [abierto, caso.id, caso.estado, caso.foto_pendiente]);
  const envio = useAccion();
  const tarjeta = useRef(null);
  const reparando = caso.estado === "En reparación";
  const puedeEnviar = !caso.foto_pendiente && (reparando || caso.estado === "Requiere más evidencia");

  useEffect(() => {
    if (!destacado) return;
    setAbierto(true);
    tarjeta.current.scrollIntoView({ block: "center", behavior: "smooth" });
  }, [destacado]);

  const enviar = (e) => {
    e.preventDefault();
    envio.ejecutar(async () => {
      await api.enviarFoto(caso.id, { foto, comentario });
      setFoto(null);
      setComentario("");
      await alCambiar();
    });
  };

  return (
    <article className="caso" ref={tarjeta}>
      {caso.foto_id ? <img src={urlFoto(caso.foto_id)} alt="" /> : <div className="sin-foto">Sin foto</div>}
      <div className="caso-cuerpo">
        <h3>{caso.tipo ?? "Falla en revisión"}</h3>
        <p className="datos">{caso.recinto}. Reportada el {fecha(caso.fecha_reporte)}.</p>
        <Avance estado={caso.estado} />
        {reparando && <p className="datos">{caso.subcontratista}, con plazo hasta el {fecha(caso.plazo_solucion)}.</p>}
        {caso.foto_pendiente && <p className="datos">Tu foto está en revisión.</p>}
        {puedeEnviar && (
          <form className="envio" onSubmit={enviar}>
            <CampoFoto foto={foto} alElegir={setFoto} texto={reparando ? "Foto después de la reparación" : "Nueva foto de la falla"} />
            {foto && (
              <>
                <label className="campo">
                  Comentario (opcional)
                  <textarea rows="2" maxLength="1000" value={comentario} onChange={(e) => setComentario(e.target.value)} />
                </label>
                <button className="principal" disabled={envio.ocupado}>{envio.ocupado ? "Enviando foto" : "Enviar foto"}</button>
              </>
            )}
            <Error>{envio.error}</Error>
          </form>
        )}
        <button className="enlace" aria-expanded={abierto} onClick={() => setAbierto(!abierto)}>
          {abierto ? "Ocultar historial" : "Ver historial"}
        </button>
        {abierto && <Error>{detalle.error}</Error>}
        {abierto && detalle.datos && (
          <ol className="historial">
            {detalle.datos.historial.map((h, i) => (
              <li key={i}>
                <strong>{h.accion}</strong>
                {h.detalle && <span>{h.detalle}</span>}
                <small>{h.actor}, {fechaHora(h.creada_en)}</small>
              </li>
            ))}
          </ol>
        )}
      </div>
    </article>
  );
}
