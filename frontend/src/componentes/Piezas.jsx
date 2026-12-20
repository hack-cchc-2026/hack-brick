import { useEffect, useState } from "react";

const PASOS = ["Detectado", "En diagnóstico", "En reparación", "Cerrado conforme"];

/** Avance del caso como una hilera de cerámicas que se van colocando. */
export function Avance({ estado }) {
  const pide = estado === "Requiere más evidencia";
  const paso = pide ? 0 : PASOS.indexOf(estado);
  return (
    <span className="avance">
      <span className="avance-piezas" aria-hidden="true">
        {PASOS.map((p, i) => (
          <i key={p} className={i > paso ? "" : pide ? "pieza-pide" : paso === 3 ? "pieza-lista" : "pieza-puesta"} />
        ))}
      </span>
      {estado}
    </span>
  );
}

export const Riesgo = ({ nivel }) => (nivel ? <span className={`riesgo riesgo-${nivel}`}>Riesgo {nivel}</span> : null);

export const Error = ({ children }) => (children ? <p className="error" role="alert">{children}</p> : null);

/** Selector de foto con vista previa. */
export function CampoFoto({ foto, alElegir, texto }) {
  const [previa, setPrevia] = useState(null);
  const [visible, setVisible] = useState(true);
  useEffect(() => {
    setVisible(true);
    if (!foto) return setPrevia(null);
    const url = URL.createObjectURL(foto);
    setPrevia(url);
    return () => URL.revokeObjectURL(url);
  }, [foto]);
  return (
    <label className={`campo-foto ${foto ? "con-foto" : ""}`}>
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif"
        onChange={(e) => e.target.files[0] && alElegir(e.target.files[0])}
      />
      {/* El navegador no muestra HEIC; en ese caso se indica el nombre del archivo. */}
      {previa && visible && <img src={previa} alt="Foto elegida" onError={() => setVisible(false)} />}
      <span>{foto ? (visible ? "Cambiar foto" : `${foto.name}. Cambiar foto`) : texto}</span>
    </label>
  );
}
