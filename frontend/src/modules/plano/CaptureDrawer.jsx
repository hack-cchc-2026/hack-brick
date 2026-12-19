import { AudioLines, Camera, Check, Mic, MicOff, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

export default function CaptureDrawer({ room, onClose, onSubmit, busy }) {
  const [photo, setPhoto] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const [note, setNote] = useState("");
  const [recording, setRecording] = useState(false);
  const [audio, setAudio] = useState(null);
  const [error, setError] = useState("");
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);

  useEffect(() => {
    if (!photo) {
      setPhotoPreview("");
      return undefined;
    }
    const url = URL.createObjectURL(photo);
    setPhotoPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  useEffect(() => () => {
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
  }, []);

  async function toggleRecording() {
    setError("");
    if (recording) {
      recorderRef.current?.stop();
      setRecording(false);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError("Este navegador no permite grabar audio. Puedes escribir una nota.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        if (blob.size) setAudio(new File([blob], "nota-voz.webm", { type: blob.type }));
        stream.getTracks().forEach((track) => track.stop());
      };
      recorder.start();
      setRecording(true);
    } catch {
      setError("No se pudo acceder al micrófono. Revisa los permisos del navegador.");
    }
  }

  function submit(event) {
    event.preventDefault();
    if (!photo) {
      setError("Agrega una foto del hallazgo antes de continuar.");
      return;
    }
    onSubmit({ fotoAntes: photo, audioNota: audio, textoNota: note, etapa: "postventa" });
  }

  return (
    <div className="overlay-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="drawer-panel" role="dialog" aria-modal="true" aria-labelledby="capture-title">
        <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4">
          <div>
            <p className="eyebrow">Captura en terreno · {room?.nombre}</p>
            <h2 id="capture-title" className="mt-1 text-xl font-bold text-ink">Nueva observación</h2>
          </div>
          <button onClick={onClose} className="icon-button" aria-label="Cerrar captura"><X size={18} /></button>
        </div>
        <form onSubmit={submit} className="flex min-h-0 flex-1 flex-col">
          <div className="drawer-scroll space-y-5 px-5 py-5">
            <div className="rounded-xl bg-brand-50 px-3 py-2.5 text-sm font-semibold text-brand-800">
              Etapa: Postventa
            </div>
            <div>
              <p className="field-label">Foto del hallazgo <span className="text-rose-600">*</span></p>
              <label className="mt-2 flex min-h-40 cursor-pointer flex-col items-center justify-center overflow-hidden rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 text-center hover:border-brand-400 hover:bg-brand-50/40">
                {photoPreview ? (
                  <img src={photoPreview} alt="Vista previa de la observación" className="h-48 w-full object-cover" />
                ) : (
                  <>
                    <span className="mb-2 grid h-11 w-11 place-items-center rounded-2xl bg-white text-brand-700 shadow-sm"><Camera size={21} /></span>
                    <span className="text-sm font-semibold text-slate-700">Tomar o subir foto</span>
                    <span className="mt-1 text-xs text-slate-500">JPG, PNG o HEIC</span>
                  </>
                )}
                <input className="sr-only" type="file" accept="image/*" capture="environment" onChange={(event) => setPhoto(event.target.files?.[0] || null)} />
              </label>
            </div>
            <label className="field-label">
              Nota para BrickIA <span className="font-normal text-slate-400">(opcional)</span>
              <textarea className="input-control mt-2 min-h-24 resize-y" placeholder="Describe brevemente lo que observas…" value={note} onChange={(event) => setNote(event.target.value)} />
            </label>
            <button type="button" onClick={toggleRecording} className={recording ? "flex w-full items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-700" : "secondary-button w-full justify-center"}>
              {recording ? <><MicOff size={17} /> Detener grabación</> : <><Mic size={17} /> {audio ? "Grabar nota de voz otra vez" : "Grabar nota de voz"}</>}
            </button>
            {audio && !recording && <p className="flex items-center gap-2 text-xs text-emerald-700"><AudioLines size={15} /> Nota de voz adjunta</p>}
            {recording && <p className="animate-pulse text-center text-xs font-medium text-rose-600">Grabando… toca para detener</p>}
            {error && <p role="alert" className="rounded-xl bg-rose-50 px-3 py-2 text-sm text-rose-700">{error}</p>}
            <div className="rounded-xl bg-brand-50 p-3 text-xs leading-5 text-brand-800">
              BrickIA propondrá una clasificación y un responsable. La asignación solo se notifica después de tu confirmación.
            </div>
          </div>
          <div className="border-t border-slate-100 p-4">
            <button className="primary-button w-full justify-center py-3" disabled={busy || recording}>
              {busy ? "Analizando…" : <><Check size={17} /> Analizar observación</>}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
