import { useState, useEffect } from 'react';
import { fetchRefreshToken } from './api';

export function useSessionManager(segundosCuentaAtras = 30) {
    const [mostrarPopup, setMostrarPopup] = useState(false);
    const [cuentaAtras, setCuentaAtras] = useState(segundosCuentaAtras);

    useEffect(() => {
        let intervalo;

        if (mostrarPopup && cuentaAtras > 0) {
            intervalo = setInterval(() => {
                setCuentaAtras((prev) => prev - 1);
            }, 1000);
        } else if (mostrarPopup && cuentaAtras === 0) {
            setMostrarPopup(false);
            
            // eliminamos ambos tokens del navegador
            localStorage.removeItem('token');
            localStorage.removeItem('refresh_token');
            
            // se redirige al login
            window.location.href = '/login';
        }

        return () => {
            if (intervalo) clearInterval(intervalo);
        };
    }, [mostrarPopup, cuentaAtras]);

    // funciones
    const manejarInactividad = () => {
        setCuentaAtras(segundosCuentaAtras);
        setMostrarPopup(true); 
    };

    const renovarSesion = async () => {
        try {
            const data = await fetchRefreshToken();
            
            // Sobrescribimos el Access Token 
            localStorage.setItem('token', data.access_token);
            // Si la API también devuelve un nuevo Refresh Token, lo actualizamos (opcional)
            if (data.refresh_token) {
                localStorage.setItem('refresh_token', data.refresh_token);
            }
            
            // Ocultamos el popup y restauramos el tiempo
            setCuentaAtras(30);
            setMostrarPopup(false); 

        } catch (error) {
            console.error("Fallo al renovar la sesión. Expulsando usuario...", error);
            
            // Si falla la renovación, limpiamos y lo mandamos al login
            setMostrarPopup(false);
            localStorage.removeItem('token');
            localStorage.removeItem('refresh_token');
            window.location.href = '/login'; 
        }
    };

    return {
        mostrarPopup,
        cuentaAtras,
        manejarInactividad,
        renovarSesion
    };
}