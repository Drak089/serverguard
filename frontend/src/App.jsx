import { Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import ServerDetail from './pages/ServerDetail'
import Alerts from './pages/Alerts'
import Services from './pages/Services'

function PrivateRoute({ children }) {
  return localStorage.getItem('sg_token') ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
      <Route path="/servers/:hostId" element={<PrivateRoute><ServerDetail /></PrivateRoute>} />
      <Route path="/alerts"   element={<PrivateRoute><Alerts /></PrivateRoute>} />
      <Route path="/services" element={<PrivateRoute><Services /></PrivateRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
