import { useEffect, useState } from 'react';
import { FileText, TrendingUp, DollarSign, AlertCircle } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const Reportes = () => {
    const [balanceIVA, setBalanceIVA] = useState({
        iva_debito: 0,
        iva_credito: 0,
        saldo_iva: 0
    });

    const [monthlyData, setMonthlyData] = useState([]);

    useEffect(() => {
        loadBalanceIVA();
        loadMonthlyReport();
    }, []);

    const loadBalanceIVA = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/reportes/balance-iva');
            const data = await response.json();
            setBalanceIVA(data);
        } catch (error) {
            console.error('Error loading balance IVA:', error);
        }
    };

    const loadMonthlyReport = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/reportes/mensual');
            const data = await response.json();
            setMonthlyData(data);
        } catch (error) {
            console.error('Error loading monthly report:', error);
        }
    };

    const formatMoney = (value: number) => {
        return new Intl.NumberFormat('es-AR', {
            style: 'currency',
            currency: 'ARS',
            minimumFractionDigits: 0
        }).format(value);
    };

    return (
        <div>
            <div className="flex items-center gap-3 mb-8">
                <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                    <FileText className="w-8 h-8 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">Reportes</h2>
                    <p className="text-gray-500">Informes y análisis financieros</p>
                </div>
            </div>

            {/* Balance IVA */}
            <div className="bg-card rounded-2xl p-6 shadow-sm mb-8">
                <h3 className="text-xl font-bold mb-6 flex items-center gap-2">
                    <AlertCircle className="w-6 h-6 text-primary" />
                    Balance de IVA
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="bg-red-50 rounded-xl p-6">
                        <p className="text-sm text-red-600 font-semibold mb-2">IVA Débito (Ventas)</p>
                        <p className="text-3xl font-bold text-red-700">{formatMoney(balanceIVA.iva_debito)}</p>
                    </div>

                    <div className="bg-green-50 rounded-xl p-6">
                        <p className="text-sm text-green-600 font-semibold mb-2">IVA Crédito (Compras)</p>
                        <p className="text-3xl font-bold text-green-700">{formatMoney(balanceIVA.iva_credito)}</p>
                    </div>

                    <div className={`rounded-xl p-6 ${balanceIVA.saldo_iva > 0 ? 'bg-amber-50' : 'bg-blue-50'}`}>
                        <p className={`text-sm font-semibold mb-2 ${balanceIVA.saldo_iva > 0 ? 'text-amber-600' : 'text-blue-600'}`}>
                            {balanceIVA.saldo_iva > 0 ? 'A Pagar' : 'A Favor'}
                        </p>
                        <p className={`text-3xl font-bold ${balanceIVA.saldo_iva > 0 ? 'text-amber-700' : 'text-blue-700'}`}>
                            {formatMoney(Math.abs(balanceIVA.saldo_iva))}
                        </p>
                    </div>
                </div>
            </div>

            {/* Monthly Revenue Chart */}
            {monthlyData.length > 0 && (
                <div className="bg-card rounded-2xl p-6 shadow-sm mb-8">
                    <h3 className="text-xl font-bold mb-6 flex items-center gap-2">
                        <TrendingUp className="w-6 h-6 text-primary" />
                        Evolución Mensual
                    </h3>

                    <ResponsiveContainer width="100%" height={350}>
                        <BarChart data={monthlyData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                            <XAxis dataKey="mes" stroke="#6B7280" />
                            <YAxis stroke="#6B7280" />
                            <Tooltip
                                contentStyle={{ backgroundColor: '#FFF', border: '1px solid #E5E7EB', borderRadius: '8px' }}
                                formatter={(value: any) => formatMoney(value)}
                            />
                            <Bar dataKey="ventas" fill="#FF6B35" radius={[8, 8, 0, 0]} name="Ventas" />
                            <Bar dataKey="ganancia" fill="#10B981" radius={[8, 8, 0, 0]} name="Ganancia" />
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            )}

            {/* Quick Stats */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="bg-card rounded-2xl p-6 shadow-sm">
                    <h3 className="text-lg font-bold mb-4 flex items-center gap-2">
                        <DollarSign className="w-5 h-5 text-primary" />
                        Resumen Financiero
                    </h3>
                    <div className="space-y-3">
                        <div className="flex justify-between items-center py-2 border-b border-gray-100">
                            <span className="text-gray-600">Rentabilidad Promedio</span>
                            <span className="font-bold text-green-600">~ 25%</span>
                        </div>
                        <div className="flex justify-between items-center py-2 border-b border-gray-100">
                            <span className="text-gray-600">Costo IVA Efectivo</span>
                            <span className="font-bold">{balanceIVA.saldo_iva > 0 ? formatMoney(balanceIVA.saldo_iva) : '-'}</span>
                        </div>
                        <div className="flex justify-between items-center py-2">
                            <span className="text-gray-600">Estado</span>
                            <span className={`px-3 py-1 rounded-full text-xs font-semibold ${balanceIVA.saldo_iva > 0 ? 'bg-amber-100 text-amber-700' : 'bg-green-100 text-green-700'}`}>
                                {balanceIVA.saldo_iva > 0 ? 'Debe IVA' : 'IVA a Favor'}
                            </span>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-2xl p-6 shadow-sm">
                    <h3 className="text-lg font-bold mb-4">Información</h3>
                    <div className="space-y-3 text-sm text-gray-600">
                        <p>
                            <span className="font-semibold text-gray-900">Balance de IVA:</span> Calculado en base a las ventas y compras registradas.
                        </p>
                        <p>
                            <span className="font-semibold text-gray-900">Período fiscal:</span> Los datos reflejan el mes corriente.
                        </p>
                        <p>
                            <span className="font-semibold text-gray-900">Actualización:</span> Los reportes se actualizan en tiempo real con cada operación.
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Reportes;
