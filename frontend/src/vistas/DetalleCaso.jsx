import { useState } from "react";
import { api, urlFicha, urlFoto } from "../api/servicios.js";
import { Avance, Error, Riesgo } from "../componentes/Piezas.jsx";
import { COMPARACIONES, SEVERIDADES, contar, fecha, fechaHora, hoy } from "../formato.js";
import { useAccion, useDatos } from "../ganchos.js";

export default function DetalleCaso({ id, catalogo, version, alCambiar }) {
  const { datos: caso, error, setDatos } = useDatos(() => api.falla(id), [id, version], 4000);
  const accion = useAccion();
  if (!caso) return error ? <Error>{error}</Error> : <p className="vacio">Cargando caso</p>;

  const hacer = (llamada) =>
    accion.ejecutar(async () => {
      setDatos(await llamada());
      alCambiar();
    });
  const props = { caso, hacer, ocupado: accion.ocupado };
  const cerrado = caso.estado === "Cerrado conforme";

  return (
    <article className="detalle">
      <header>
        <div className="detalle-titulo">
          <h1>{caso.tipo ?? (caso.analisis_estado === "en_curso" ? "Analizando la foto" : "Falla por clasificar")}</h1>
          <span className="etiquetas">
            <Riesgo nivel={caso.riesgo} />
            {caso.requiere_revision_manual && <span className="revision">Requiere revisión manual</span>}
          </span>
        </div>
        <p className="datos">{caso.folio}. {caso.propietario}, {caso.unidad}, {caso.recinto}. {caso.proyecto}, permiso {caso.permiso}.</p>
        <Avance estado={caso.estado} />
      </header>

      <div className="detalle-cuerpo">
        <div className="evidencia">
          <Fotos fotos={caso.fotos} />
          {caso.descripcion && <section><h2>Comentario del propietario</h2><p>{caso.descripcion}</p></section>}
          {caso.analisis && <Analisis analisis={caso.analisis} />}
          <section>
            <h2>Datos del caso</h2>
            <dl className="ficha-datos">
              <div><dt>Reportada</dt><dd>{fechaHora(caso.fecha_reporte)}</dd></div>
              <div><dt>Severidad</dt><dd>{SEVERIDADES[caso.severidad] ?? "Sin definir"}</dd></div>
              <div><dt>Subcontratista</dt><dd>{caso.subcontratista ?? "Sin asignar"}</dd></div>
              <div><dt>Plazo de solución</dt><dd>{fecha(caso.plazo_solucion)}</dd></div>
              <div><dt>Solución real</dt><dd>{caso.fecha_solucion ? fechaHora(caso.fecha_solucion) : "Pendiente"}</dd></div>
              <div><dt>Rechazos de servicio</dt><dd>{caso.rechazos_servicio}</dd></div>
            </dl>
          </section>
        </div>
        <div className="gestion">
          <section className="decision" aria-label="Decisión">
            {caso.foto_pendiente === "problema" && <DecidirProblema key={`${caso.foto_id}-${caso.codigo}`} {...props} catalogo={catalogo} />}
            {caso.estado === "En diagnóstico" && caso.propuesta && <DecidirPropuesta key={`${caso.propuesta.id}-${caso.propuesta.estado}`} {...props} />}
            {caso.foto_pendiente === "despues" && <DecidirReparacion key={caso.foto_id} {...props} />}
            {caso.estado === "Requiere más evidencia" && <p>Esperando una nueva foto del propietario.</p>}
            {caso.estado === "En reparación" && !caso.foto_pendiente && (
              <p>{caso.subcontratista} tiene plazo hasta el {fecha(caso.plazo_solucion)}. El propietario enviará la foto «después».</p>
            )}
            {cerrado && <p>Caso resuelto el {fecha(caso.fecha_solucion)} por {caso.subcontratista}.</p>}
            <Error>{accion.error}</Error>
          </section>
          <Afectados key={caso.vecinos.filter((v) => v.afectado).map((v) => v.id).join()} {...props} cerrado={cerrado} />
          <section>
            <h2>Ficha técnica del fallo</h2>
            <button className="secundario" disabled={!cerrado || accion.ocupado} onClick={() => hacer(() => api.generarFicha(id))}>
              {caso.fichas.length ? "Generar otra versión" : "Generar ficha"}
            </button>
            {!cerrado && <p className="datos">Disponible cuando apruebes la foto «después» y el caso quede cerrado.</p>}
            {caso.fichas.length > 0 && (
              <ul className="fichas">
                {caso.fichas.map((f) => (
                  <li key={f.id}><a href={urlFicha(f.id)} target="_blank" rel="noreferrer">Abrir ficha del {fechaHora(f.creada_en)}</a></li>
                ))}
              </ul>
            )}
          </section>
          <section>
            <h2>Historial</h2>
            <ol className="historial">
              {caso.historial.map((h, i) => (
                <li key={caso.historial.length - i}>
                  <strong>{h.accion}</strong>
                  {h.detalle && <span>{h.detalle}</span>}
                  <small>{h.actor}, {fechaHora(h.creada_en)}</small>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>
    </article>
  );
}

function Fotos({ fotos }) {
  if (!fotos.length) return <p className="datos">Este caso de ejemplo no tiene fotos.</p>;
  const ultima = (tipo) => fotos.findLast((f) => f.tipo === tipo);
  return (
    <div className="fotos">
      {[["Problema", ultima("problema")], ["Después", ultima("despues")]].map(([titulo, foto]) =>
        foto ? (
          <figure key={titulo}>
            <a href={urlFoto(foto.id)} target="_blank" rel="noreferrer"><img src={urlFoto(foto.id)} alt={`Foto: ${titulo.toLowerCase()}`} /></a>
            <figcaption>
              {titulo}, {foto.estado}. {fechaHora(foto.creada_en)}
              {foto.comentario && <span>{foto.comentario}</span>}
              {foto.motivo_rechazo && <span>Motivo: {foto.motivo_rechazo}</span>}
            </figcaption>
          </figure>
        ) : null,
      )}
    </div>
  );
}

function Rechazar({ texto, confirmar, obligatorio = true, ocupado, alConfirmar }) {
  const [abierto, setAbierto] = useState(false);
  const [motivo, setMotivo] = useState("");
  if (!abierto) return <button type="button" className="secundario" disabled={ocupado} onClick={() => setAbierto(true)}>{texto}</button>;
  return (
    <div className="rechazo">
      <label className="campo">
        Motivo{obligatorio ? "" : " (opcional)"}
        <textarea autoFocus rows="2" maxLength="500" value={motivo} onChange={(e) => setMotivo(e.target.value)} />
      </label>
      <div className="botones">
        <button type="button" className="peligro" disabled={ocupado || (obligatorio && !motivo.trim())} onClick={() => alConfirmar(motivo.trim())}>{confirmar}</button>
        <button type="button" className="enlace" onClick={() => setAbierto(false)}>Cancelar</button>
      </div>
    </div>
  );
}

function DecidirProblema({ caso, hacer, ocupado, catalogo }) {
  const [codigo, setCodigo] = useState(caso.codigo ?? "");
  const [severidad, setSeveridad] = useState(caso.severidad ?? "");
  const elegir = (nuevo) => {
    setCodigo(nuevo);
    // Otra falla implica otra severidad: se vuelve a la del catálogo.
    setSeveridad(nuevo === caso.codigo ? (caso.severidad ?? "") : "");
  };
  const grupos = { Cerámicas: "ceramicas", Puertas: "puertas" };
  return (
    <>
      <h2>¿La foto muestra la falla?</h2>
      {caso.analisis_estado === "en_curso" && <p>El agente está analizando la foto. Puedes esperar o clasificarla a mano.</p>}
      {caso.analisis_estado === "no_disponible" && <p>No hay análisis del agente para esta foto. Elige el tipo de falla.</p>}
      {caso.analisis_estado === "listo" && !caso.codigo && <p>El agente no reconoció una falla del catálogo en esta foto.</p>}
      <div className="filtros">
        <label className="campo">
          Tipo de falla
          <select value={codigo} onChange={(e) => elegir(e.target.value)}>
            <option value="">Elegir tipo</option>
            {Object.entries(grupos).map(([nombre, categoria]) => (
              <optgroup key={categoria} label={nombre}>
                {catalogo.tipos.filter((t) => t.categoria === categoria).map((t) => <option key={t.codigo} value={t.codigo}>{t.codigo} {t.nombre}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
        <label className="campo">
          Severidad
          <select value={severidad} onChange={(e) => setSeveridad(e.target.value)}>
            <option value="">Según el riesgo</option>
            {Object.entries(SEVERIDADES).map(([clave, nombre]) => <option key={clave} value={clave}>{nombre}</option>)}
          </select>
        </label>
      </div>
      <div className="botones">
        <button
          className="principal"
          disabled={!codigo || ocupado}
          onClick={() => hacer(() => api.decidirFoto(caso.id, { aprobada: true, codigo, severidad: severidad || null }))}
        >
          Aprobar foto
        </button>
        <Rechazar texto="Rechazar foto" confirmar="Rechazar y pedir otra" ocupado={ocupado} alConfirmar={(motivo) => hacer(() => api.decidirFoto(caso.id, { aprobada: false, motivo }))} />
      </div>
    </>
  );
}

function DecidirPropuesta({ caso, hacer, ocupado }) {
  const { propuesta } = caso;
  const [plazo, setPlazo] = useState(propuesta.plazo_sugerido < hoy() ? hoy() : propuesta.plazo_sugerido);
  const rechazada = propuesta.estado === "rechazada";
  const aprobar = () => hacer(() => api.aprobarPropuesta(caso.id, plazo));
  return (
    <>
      <h2>{rechazada ? "Elige quién hará la reparación" : "El agente propone un subcontratista"}</h2>
      <div className="propuesta">
        <div><strong>{propuesta.nombre}</strong><p>{propuesta.justificacion}</p></div>
        <span className="puntaje"><strong>{propuesta.puntaje}</strong> de 100</span>
      </div>
      <label className="campo campo-corto">
        Plazo de solución
        <input type="date" min={hoy()} value={plazo} onChange={(e) => setPlazo(e.target.value)} />
      </label>
      <div className="botones">
        {rechazada ? (
          <>
            <button className="principal" disabled={ocupado || !plazo} onClick={aprobar}>Volver a llamar a {propuesta.nombre}</button>
            <button className="secundario" disabled={ocupado || !caso.hay_alternativa} onClick={() => hacer(() => api.pedirSiguiente(caso.id))}>Pedir el siguiente mejor</button>
          </>
        ) : (
          <>
            <button className="principal" disabled={ocupado || !plazo} onClick={aprobar}>Aprobar y asignar</button>
            <Rechazar texto="Rechazar propuesta" confirmar="Rechazar propuesta" obligatorio={false} ocupado={ocupado} alConfirmar={(motivo) => hacer(() => api.rechazarPropuesta(caso.id, motivo))} />
          </>
        )}
      </div>
      {rechazada && !caso.hay_alternativa && <p className="datos">No quedan más subcontratistas de esta especialidad. Solo puedes volver a llamar al mismo.</p>}
    </>
  );
}

function DecidirReparacion({ caso, hacer, ocupado }) {
  const comparacion = caso.fotos.at(-1)?.comparacion;
  return (
    <>
      <h2>¿La reparación quedó bien?</h2>
      {comparacion && <p><strong>{COMPARACIONES[comparacion.resultado]}, según el agente.</strong> {comparacion.explicacion}</p>}
      <div className="botones">
        <button className="principal" disabled={ocupado} onClick={() => hacer(() => api.decidirFoto(caso.id, { aprobada: true }))}>Aprobar y cerrar caso</button>
        <Rechazar texto="Rechazar servicio" confirmar="Rechazar servicio" ocupado={ocupado} alConfirmar={(motivo) => hacer(() => api.decidirFoto(caso.id, { aprobada: false, motivo }))} />
      </div>
    </>
  );
}

function Analisis({ analisis }) {
  const filas = [
    ["Qué se ve", analisis.descripcion],
    ["Elemento", analisis.elemento],
    ["Causa probable", analisis.causa_probable],
    ["Medida inmediata", analisis.contencion],
    ["Reparación sugerida", analisis.accion_correctiva],
    ["Comprobar en terreno", analisis.verificacion_terreno],
    ["Evidencia", analisis.evidencia_suficiente ? "Suficiente" : analisis.observacion_foto],
  ];
  return (
    <section>
      <h2>Análisis del agente</h2>
      <p className="datos">Propuesta de la IA con confianza {analisis.confianza}. La decisión es tuya.</p>
      <dl className="ficha-datos analisis">
        {filas.filter(([, valor]) => valor).map(([nombre, valor]) => <div key={nombre}><dt>{nombre}</dt><dd>{valor}</dd></div>)}
      </dl>
    </section>
  );
}

function Afectados({ caso, hacer, ocupado, cerrado }) {
  const iniciales = caso.vecinos.filter((v) => v.afectado).map((v) => v.id);
  const [elegidos, setElegidos] = useState(new Set(iniciales));
  const cambio = elegidos.size !== iniciales.length || iniciales.some((id) => !elegidos.has(id));
  const alternar = (id) => {
    const nuevos = new Set(elegidos);
    if (!nuevos.delete(id)) nuevos.add(id);
    setElegidos(nuevos);
  };
  return (
    <section>
      <details>
        <summary><h2>{contar(caso.afectados, "propietario afectado", "propietarios afectados")}</h2></summary>
        <div className="vecinos">
          {caso.vecinos.map((v) => (
            <label key={v.id}>
              <input type="checkbox" checked={elegidos.has(v.id)} disabled={cerrado || v.id === caso.propietario_id} onChange={() => alternar(v.id)} />
              {v.unidad}, {v.nombre}
            </label>
          ))}
        </div>
        {cambio && <button className="secundario" disabled={ocupado} onClick={() => hacer(() => api.definirAfectados(caso.id, [...elegidos]))}>Guardar afectados</button>}
      </details>
    </section>
  );
}
