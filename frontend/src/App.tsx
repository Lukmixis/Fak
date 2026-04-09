import { useState } from 'react';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import Inventario from './pages/Inventario';
import Clientes from './pages/Clientes';
import VentasCompleta from './pages/Ventas';
import Proveedores from './pages/Proveedores';
import ComprasCompleta from './pages/Compras';
import Chequera from './pages/Chequera';
import Reportes from './pages/Reportes';
import './index.css';

function App() {
  const [currentPage, setCurrentPage] = useState('dashboard');

  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard />;
      case 'inventario':
        return <Inventario />;
      case 'clientes':
        return <Clientes />;
      case 'ventas':
        return <VentasCompleta />;
      case 'proveedores':
        return <Proveedores />;
      case 'compras':
        return <ComprasCompleta />;
      case 'chequera':
        return <Chequera />;
      case 'reportes':
        return <Reportes />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="flex min-h-screen">
      <Sidebar currentPage={currentPage} onNavigate={setCurrentPage} />
      <main className="flex-1 ml-64 p-8 bg-background min-h-screen">
        {renderPage()}
      </main>
    </div>
  );
}

export default App;
