const LADO_MAXIMO = 1600;

/**
 * Achica la foto en el dispositivo, para enviarla antes con datos móviles.
 * Si el navegador no puede abrirla (HEIC en Chrome), se envía el original y la convierte el servidor.
 */
export async function achicar(archivo) {
  let imagen;
  try {
    imagen = await createImageBitmap(archivo);
  } catch {
    return archivo;
  }
  const escala = Math.min(1, LADO_MAXIMO / Math.max(imagen.width, imagen.height));
  const lienzo = document.createElement("canvas");
  lienzo.width = Math.round(imagen.width * escala);
  lienzo.height = Math.round(imagen.height * escala);
  lienzo.getContext("2d").drawImage(imagen, 0, 0, lienzo.width, lienzo.height);
  imagen.close();
  const reducida = await new Promise((listo) => lienzo.toBlob(listo, "image/jpeg", 0.88));
  return reducida && reducida.size < archivo.size ? reducida : archivo;
}
