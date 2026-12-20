import { useEffect, useRef, useState } from "react";
import { api } from "../api/servicios.js";
import { Error } from "../componentes/Piezas.jsx";
import { useAccion } from "../ganchos.js";

/** Pide la clave de la demo. Si viene en el enlace (?clave=…), entra sin preguntar. */
export default function Acceso({ children }) {
  const [estado, setEstado] = useState("revisando");
  const [clave, setClave] = useState("");
  const envio = useAccion();
  const iniciado = useRef(false);

  const revisar = async () => {
    try {
      await api.salud();
      setEstado("abierto");
    } catch (fallo) {
      // Otros errores los explica la aplicación, que además permite reintentar.
      setEstado(fallo.codigo === 401 ? "cerrado" : "abierto");
    }
  };

  useEffect(() => {
    if (iniciado.current) return;
    iniciado.current = true;
    const direccion = new URL(location.href);
    const delEnlace = direccion.searchParams.get("clave");
    direccion.searchParams.delete("clave");
    history.replaceState(null, "", direccion);
    (delEnlace ? api.entrar(delEnlace).catch(() => {}) : Promise.resolve()).then(revisar);
  }, []);

  if (estado === "abierto") return children;
  if (estado === "revisando") return null;
  return (
    <main className="acceso">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          envio.ejecutar(async () => {
            await api.entrar(clave);
            await revisar();
          });
        }}
      >
        <h1>BrickIA</h1>
        <label className="campo">
          Clave de la demo
          <input value={clave} onChange={(e) => setClave(e.target.value)} autoCapitalize="none" autoCorrect="off" autoComplete="off" spellCheck="false" />
        </label>
        <button className="principal" disabled={!clave.trim() || envio.ocupado}>Entrar</button>
        <Error>{envio.error}</Error>
      </form>
    </main>
  );
}
