import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import { TrendingUp, DollarSign } from 'lucide-react';

interface Proveedor {
    id: number;
    cuit_dni: string;
    razon_social: string;
    rubro: string;
    tiene_cc: boolean;
    saldo_cc: number;
    telefono: string;
    email: string;
}

const Proveedores = () => {
    const [proveedores, setProveedores] = useState<Proveedor[]>([]);

    useEffect(() => {
        loadProveedores();
    }, []);

    const loadProveedores = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/proveedores');
            const data = await response.json();
            setProveedores(data);
        } catch (error) {
            console.error('Error loading proveedores:', error);
        }
    };

    const formatMoney = (value: number) => {
        return new Intl.NumberFormat('es-AR', {
            style: 'currency',
            currency: 'ARS',
            minimumFractionDigits: 0
        }).format(value);
    };

    const columns = [
        { key: 'razon_social', label: 'Razón Social' },
        { key: 'cuit_dni', label: 'CUIT/DNI' },
        { key: 'rubro', label: 'Rubro' },
        {
            key: 'telefono',
            label: 'Teléfono',
            render: (value: string) => value || '-'
        },
        {
            key: 'tiene_cc',
            label: 'Cuenta Corriente',
            render: (value: boolean) => (
                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${value ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'}`}>
                    {value ? 'Sí' : 'No'}
                </span>
            )
        },
        {
            key: 'saldo_cc',
            label: 'Saldo',
            render: (value: number, row: Proveedor) => row.tiene_cc ? (
                <span className={`font-semibold ${value > 0 ? 'text-red-600' : 'text-gray-600'}`}>
                    {formatMoney(value || 0)}
                </span>
            ) : <span className="text-gray-400">-</span>
        }
    ];

    return (
        <div>
            <div className="flex items-center gap-3 mb-8">
                <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                    <TrendingUp className="w-8 h-8 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">Proveedores</h2>
                    <p className="text-gray-500">Gestión de proveedores y cuenta corriente</p>
                </div>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-blue-100 rounded-lg">
                            <TrendingUp className="w-6 h-6 text-blue-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Total Proveedores</p>
                            <p className="text-2xl font-bold">{proveedores.length}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-green-100 rounded-lg">
                            <DollarSign className="w-6 h-6 text-green-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Con Cuenta Corriente</p>
                            <p className="text-2xl font-bold">{proveedores.filter(p => p.tiene_cc).length}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-red-100 rounded-lg">
                            <DollarSign className="w-6 h-6 text-red-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Saldo Total Adeudado</p>
                            <p className="text-2xl font-bold text-red-600">
                                {formatMoney(proveedores.reduce((acc, p) => acc + (p.saldo_cc || 0), 0))}
                            </p>
                        </div>
                    </div>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={proveedores}
                emptyMessage="No hay proveedores registrados"
            />
        </div>
    );
};

export default Proveedores;
