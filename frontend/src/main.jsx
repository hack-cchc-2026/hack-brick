import "@fontsource-variable/archivo";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import Acceso from "./vistas/Acceso.jsx";
import "./estilos.css";

createRoot(document.getElementById("raiz")).render(
  <Acceso>
    <App />
  </Acceso>,
);
