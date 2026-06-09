import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ProtectedRoute } from './components/common/ProtectedRoute';
import { Home } from './components/Home';
import Login  from './components/Login';

function App() {
    return (
        <BrowserRouter>
            <Routes>
                {/* RUTAS PÚBLICAS (No necesitan autenticación) */}
                <Route path="/login" element={<Login />} />

                {/* RUTAS PRIVADAS */}
                <Route element={<ProtectedRoute />}>
                    <Route path="/" element={<Navigate to="/home" replace />} />
                    <Route path="/home" element={<Home />} />
                </Route>

                <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
        </BrowserRouter>
    );
}

export default App;