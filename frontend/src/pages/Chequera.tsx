import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import { CreditCard, CheckCircle, XCircle, Clock } from 'lucide-react';

interface Cheque {
    id: number;
    numero: string;
    banco: string;
    fecha_emision: string;
    fecha_cobro: string;
    monto: number;
    estado: string;
    cuit_emisor: string;
}

const Chequera = () => {
    const [cheques, setCheques] = useState<Cheque[]>([]);

    useEffect(() => {
        loadCheques();
    }, []);

    const loadCheques = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/cheques');
            const data = await response.json();
            setCheques(data);
        } catch (error) {
            console.error('Error loading cheques:', error);
        }
    };

    const formatMoney = (value: number) => {
        return new Intl.NumberFormat('es-AR', {
            style: 'currency',
            currency: 'ARS',
            minimumFractionDigits: 0
        }).format(value);
    };

    const getEstadoBadge = (estado: string) => {
        const badges: Record<string, { bg: string; text: string; label: string }> = {
            'pendiente': { bg: 'bg-amber-100', text: 'text-amber-700', label: 'Pendiente' },
            'cobrado': { bg: 'bg-green-100', text: 'text-green-700', label: 'Cobrado' },
            'endosado': { bg: 'bg-blue-100', text: 'text-blue-700', label: 'Endosado' },
            'rechazado': { bg: 'bg-red-100', text: 'text-red-700', label: 'Rechazado' }
        };

        const badge = badges[estado] || badges['pendiente'];
        return (
            <span className={`px-3 py-1 rounded-full text-xs font-semibold ${badge.bg} ${badge.text}`}>
                {badge.label}
            </span>
        );
    };

    const columns = [
        { key: 'numero', label: 'Número' },
        { key: 'banco', label: 'Banco' },
        { key: 'cuit_emisor', label: 'CUIT Emisor' },
        {
            key: 'fecha_emision',
            label: 'Fecha Emisión',
            render: (value: string) => new Date(value).toLocaleDateString('es-AR')
        },
        {
            key: 'fecha_cobro',
            label: 'Fecha Cobro',
            render: (value: string) => new Date(value).toLocaleDateString('es-AR')
        },
        {
            key: 'monto',
            label: 'Monto',
            render: (value: number) => (
                <span className="font-semibold">{formatMoney(value)}</span>
            )
        },
        {
            key: 'estado',
            label: 'Estado',
            render: (value: string) => getEstadoBadge(value)
        }
    ];

    const stats = {
        total: cheques.length,
        pendientes: cheques.filter(c => c.estado === 'pendiente').length,
        cobrados: cheques.filter(c => c.estado === 'cobrado').length,
        rechazados: cheques.filter(c => c.estado === 'rechazado').length,
        montoPendiente: cheques.filter(c => c.estado === 'pendiente').reduce((acc, c) => acc + c.monto, 0)
    };

    return (
        <div>
            <div className="flex items-center gap-3 mb-8">
                <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                    <CreditCard className="w-8 h-8 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">Chequera</h2>
                    <p className="text-gray-500">Gestión de cheques recibidos</p>
                </div>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-amber-100 rounded-lg">
                            <Clock className="w-6 h-6 text-amber-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Pendientes</p>
                            <p className="text-2xl font-bold">{stats.pendientes}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-green-100 rounded-lg">
                            <CheckCircle className="w-6 h-6 text-green-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Cobrados</p>
                            <p className="text-2xl font-bold">{stats.cobrados}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-red-100 rounded-lg">
                            <XCircle className="w-6 h-6 text-red-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Rechazados</p>
                            <p className="text-2xl font-bold">{stats.rechazados}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-blue-100 rounded-lg">
                            <CreditCard className="w-6 h-6 text-blue-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Valor Pendiente</p>
                            <p className="text-xl font-bold">{formatMoney(stats.montoPendiente)}</p>
                        </div>
                    </div>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={cheques}
                emptyMessage="No hay cheques registrados"
            />
        </div>
    );
};

export default Chequera;
