import { useEffect, useRef } from "react";

/** Hook para detectar inactividad del usuario.*/
export function useIdleTimer(onIdle, tiempoLimite = 1800000) {
  const temporizadorRef = useRef(null);

  useEffect(() => {
    // Reinicia la cuenta atrás
    const reiniciarTemporizador = () => {
      if (temporizadorRef.current) {
        clearTimeout(temporizadorRef.current);
      }
      temporizadorRef.current = setTimeout(onIdle, tiempoLimite);
    };

    // detectores de actividad
    const eventosActividad = ["mousemove", "keydown", "click", "scroll"];
    eventosActividad.forEach((evento) => {
      window.addEventListener(evento, reiniciarTemporizador);
    });

    reiniciarTemporizador();

    // LIMPIEZA
    // Cuando el componente se desmonta, borramos los eventos para no consumir memoria
    return () => {
      if (temporizadorRef.current) clearTimeout(temporizadorRef.current);
      eventosActividad.forEach((evento) => {
        window.removeEventListener(evento, reiniciarTemporizador);
      });
    };
  }, [onIdle, tiempoLimite]);
}
