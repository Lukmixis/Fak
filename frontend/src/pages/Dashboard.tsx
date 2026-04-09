import { DollarSign, TrendingUp, ShoppingBag, AlertCircle } from 'lucide-react';
import StatCard from '../components/StatCard';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { useEffect, useState } from 'react';

interface DashboardData {
    ventasHoy: number;
    gananciaHoy: number;
    cantidadVentas: number;
    ivaBalance: number;
}

const Dashboard = () => {
    const [data, setData] = useState<DashboardData>({
        ventasHoy: 0,
        gananciaHoy: 0,
        cantidadVentas: 0,
        ivaBalance: 0
    });

    const [ventas, setVentas] = useState<any[]>([]);

    useEffect(() => {
        // Fetch data from API
        fetch('http://localhost:8000/api/ventas/hoy/resumen')
            .then(res => res.json())
            .then(data => {
                setData({
                    ventasHoy: data.total_facturado || 0,
                    gananciaHoy: data.ganancia_neta || 0,
                    cantidadVentas: data.cantidad_ventas || 0,
                    ivaBalance: 0
                });
            })
            .catch(err => console.error('Error loading dashboard data:', err));

        // Fetch recent sales
        fetch('http://localhost:8000/api/ventas?limit=5')
            .then(res => res.json())
            .then(data => setVentas(data))
            .catch(err => console.error('Error loading sales:', err));
    }, []);

    const monthlyData = [
        { month: 'Ene', ventas: 45000 },
        { month: 'Feb', ventas: 52000 },
        { month: 'Mar', ventas: 48000 },
        { month: 'Abr', ventas: 61000 },
        { month: 'May', ventas: 75490 },
    ];

    const categoryData = [
        { name: 'Mostrador', value: 54345, color: '#FF6B35' },
        { name: 'MercadoLibre', value: 21145, color: '#FFA500' },
    ];

    const formatMoney = (value: number) => {
        return new Intl.NumberFormat('es-AR', {
            style: 'currency',
            currency: 'ARS',
            minimumFractionDigits: 0
        }).format(value);
    };

    return (
        <div>
            <div className="mb-8">
                <h2 className="text-2xl font-bold text-text-primary mb-1">Dashboard</h2>
                <p className="text-text-secondary">{new Date().toLocaleDateString('es-AR', {
                    weekday: 'long',
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric'
                })}</p>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
                <StatCard
                    title="Ventas Hoy"
                    value={formatMoney(data.ventasHoy)}
                    change={9}
                    icon={<DollarSign className="w-6 h-6" />}
                    colorClass="bg-primary"
                />
                <StatCard
                    title="Ganancia Neta"
                    value={formatMoney(data.gananciaHoy)}
                    change={12}
                    icon={<TrendingUp className="w-6 h-6" />}
                    colorClass="bg-green-600"
                />
                <StatCard
                    title="Operaciones"
                    value={data.cantidadVentas}
                    icon={<ShoppingBag className="w-6 h-6" />}
                    colorClass="bg-amber-600"
                />
                <StatCard
                    title="IVA Balance"
                    value={formatMoney(Math.abs(data.ivaBalance))}
                    icon={<AlertCircle className="w-6 h-6" />}
                    colorClass="bg-blue-600"
                />
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                {/* Revenue Chart */}
                <div className="bg-card rounded-2xl p-6 shadow-sm border border-sidebar-hover">
                    <h3 className="text-lg font-semibold text-text-primary mb-6">Ingresos Mensuales</h3>
                    <ResponsiveContainer width="100%" height={300}>
                        <BarChart data={monthlyData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                            <XAxis dataKey="month" stroke="#94a3b8" />
                            <YAxis stroke="#94a3b8" />
                            <Tooltip
                                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#f8fafc' }}
                                formatter={(value: any) => formatMoney(value)}
                            />
                            <Bar dataKey="ventas" fill="#1a5f7a" radius={[8, 8, 0, 0]} />
                        </BarChart>
                    </ResponsiveContainer>
                </div>

                {/* Category Distribution */}
                <div className="bg-card rounded-2xl p-6 shadow-sm border border-sidebar-hover">
                    <h3 className="text-lg font-semibold text-text-primary mb-6">Distribución por Canal</h3>
                    <ResponsiveContainer width="100%" height={300}>
                        <PieChart>
                            <Pie
                                data={categoryData}
                                cx="50%"
                                cy="50%"
                                innerRadius={60}
                                outerRadius={100}
                                paddingAngle={5}
                                dataKey="value"
                            >
                                {categoryData.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={entry.color} />
                                ))}
                            </Pie>
                            <Tooltip
                                contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#f8fafc' }}
                                formatter={(value: any) => formatMoney(value)}
                            />
                        </PieChart>
                    </ResponsiveContainer>
                    <div className="flex justify-center gap-6 mt-4">
                        {categoryData.map((item, index) => (
                            <div key={index} className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }}></div>
                                <span className="text-sm text-text-secondary">{item.name}</span>
                                <span className="text-sm font-semibold text-text-primary">{formatMoney(item.value)}</span>
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Recent Sales Table */}
            <div className="bg-card rounded-2xl p-6 shadow-sm border border-sidebar-hover">
                <h3 className="text-lg font-semibold text-text-primary mb-6">Últimas Ventas</h3>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead>
                            <tr className="border-b border-sidebar-hover">
                                <th className="text-left py-3 px-4 text-sm font-semibold text-text-secondary">Fecha</th>
                                <th className="text-left py-3 px-4 text-sm font-semibold text-text-secondary">Tipo</th>
                                <th className="text-left py-3 px-4 text-sm font-semibold text-text-secondary">Pago</th>
                                <th className="text-right py-3 px-4 text-sm font-semibold text-text-secondary">Total</th>
                                <th className="text-right py-3 px-4 text-sm font-semibold text-text-secondary">Ganancia</th>
                                <th className="text-center py-3 px-4 text-sm font-semibold text-text-secondary">Estado</th>
                            </tr>
                        </thead>
                        <tbody>
                            {ventas.length === 0 ? (
                                <tr>
                                    <td colSpan={6} className="text-center py-8 text-text-muted">
                                        No hay ventas registradas
                                    </td>
                                </tr>
                            ) : (
                                ventas.map((venta, index) => (
                                    <tr key={index} className="border-b border-sidebar-hover hover:bg-sidebar-hover transition-colors">
                                        <td className="py-3 px-4 text-sm text-text-primary">
                                            {new Date(venta.fecha).toLocaleDateString('es-AR')}
                                        </td>
                                        <td className="py-3 px-4 text-sm text-text-secondary">{venta.tipo_venta}</td>
                                        <td className="py-3 px-4 text-sm text-text-secondary">{venta.metodo_pago || '-'}</td>
                                        <td className="py-3 px-4 text-sm text-right font-semibold text-text-primary">
                                            {formatMoney(venta.total)}
                                        </td>
                                        <td className={`py-3 px-4 text-sm text-right font-semibold ${venta.ganancia_neta >= 0 ? 'text-green-500' : 'text-red-500'
                                            }`}>
                                            {formatMoney(venta.ganancia_neta)}
                                        </td>
                                        <td className="py-3 px-4 text-center">
                                            <span className={`inline-block px-3 py-1 rounded-full text-xs font-semibold ${venta.entregado === 'entregado'
                                                ? 'bg-green-900/30 text-green-400 border border-green-800'
                                                : 'bg-amber-900/30 text-amber-400 border border-amber-800'
                                                }`}>
                                                {venta.entregado || '-'}
                                            </span>
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
