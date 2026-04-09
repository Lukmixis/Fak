import { Home, ShoppingCart, Package, Users, TrendingUp, FileText, CreditCard } from 'lucide-react';
import { useState } from 'react';

interface SidebarProps {
    currentPage: string;
    onNavigate: (page: string) => void;
}

const Sidebar = ({ currentPage, onNavigate }: SidebarProps) => {
    const [isCollapsed, setIsCollapsed] = useState(false);

    const menuItems = [
        { id: 'dashboard', label: 'Dashboard', icon: Home },
        { id: 'ventas', label: 'Ventas', icon: ShoppingCart },
        { id: 'compras', label: 'Compras', icon: Package },
        { id: 'clientes', label: 'Clientes', icon: Users },
        { id: 'proveedores', label: 'Proveedores', icon: TrendingUp },
        { id: 'inventario', label: 'Inventario', icon: Package },
        { id: 'chequera', label: 'Chequera', icon: CreditCard },
        { id: 'reportes', label: 'Reportes', icon: FileText },
    ];

    return (
        <aside
            className={`h-screen bg-sidebar text-text-primary fixed left-0 top-0 transition-all duration-300 border-r border-sidebar-hover ${isCollapsed ? 'w-20' : 'w-64'
                }`}
        >
            <div className="p-6 flex items-center justify-between border-b border-sidebar-hover">
                {!isCollapsed && <h1 className="text-2xl font-bold text-secondary">Ferronik</h1>}
                <button
                    onClick={() => setIsCollapsed(!isCollapsed)}
                    className="p-2 hover:bg-sidebar-hover rounded-lg transition-colors text-text-secondary hover:text-text-primary"
                >
                    {isCollapsed ? '→' : '←'}
                </button>
            </div>

            <nav className="mt-6">
                {menuItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = currentPage === item.id;

                    return (
                        <button
                            key={item.id}
                            onClick={() => onNavigate(item.id)}
                            className={`w-full flex items-center gap-4 px-6 py-3 transition-colors ${isActive
                                ? 'bg-sidebar-active text-text-primary border-r-4 border-secondary'
                                : 'text-text-secondary hover:bg-sidebar-hover hover:text-text-primary'
                                }`}
                        >
                            <Icon className="w-5 h-5" />
                            {!isCollapsed && <span>{item.label}</span>}
                        </button>
                    );
                })}
            </nav>
        </aside>
    );
};

export default Sidebar;
