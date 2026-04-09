import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import Modal from '../components/Modal';
import { Edit2, Eye, Users, DollarSign } from 'lucide-react';

interface Client {
    id: number;
    nombre: string;
    cuit: string;
    email: string;
    telefono: string;
    descripcion: string;
    tipo_fiscal: string;
    saldo_cuenta_corriente?: number;
}

const Clientes = () => {
    const [clients, setClients] = useState<Client[]>([]);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [isViewModalOpen, setIsViewModalOpen] = useState(false);
    const [editingClient, setEditingClient] = useState<Client | null>(null);
    const [viewingClient, setViewingClient] = useState<Client | null>(null);
    const [formData, setFormData] = useState<Partial<Client>>({
        nombre: '',
        cuit: '',
        email: '',
        telefono: '',
        descripcion: 'CF',
        tipo_fiscal: 'consumidor_final'
    });

    useEffect(() => {
        loadClients();
    }, []);

    const loadClients = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/clientes');
            const data = await response.json();
            setClients(data);
        } catch (error) {
            console.error('Error loading clients:', error);
        }
    };

    const handleAdd = () => {
        setEditingClient(null);
        setFormData({
            nombre: '',
            cuit: '',
            email: '',
            telefono: '',
            descripcion: 'CF',
            tipo_fiscal: 'consumidor_final'
        });
        setIsModalOpen(true);
    };

    const handleEdit = (client: Client) => {
        setEditingClient(client);
        setFormData(client);
        setIsModalOpen(true);
    };

    const handleView = (client: Client) => {
        setViewingClient(client);
        setIsViewModalOpen(true);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const url = editingClient
                ? `http://localhost:8000/api/clientes/${editingClient.id}`
                : 'http://localhost:8000/api/clientes';

            const method = editingClient ? 'PUT' : 'POST';

            await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });

            setIsModalOpen(false);
            loadClients();
        } catch (error) {
            console.error('Error saving client:', error);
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
        { key: 'nombre', label: 'Nombre' },
        { key: 'cuit', label: 'CUIT/DNI' },
        { key: 'descripcion', label: 'Tipo' },
        {
            key: 'telefono',
            label: 'Teléfono',
            render: (value: string) => value || '-'
        },
        {
            key: 'saldo_cuenta_corriente',
            label: 'Saldo CC',
            render: (value: number) => (
                <span className={`font-semibold ${value > 0 ? 'text-red-600' : value < 0 ? 'text-green-600' : 'text-gray-600'}`}>
                    {formatMoney(value || 0)}
                </span>
            )
        },
        {
            key: 'actions',
            label: 'Acciones',
            render: (_: any, row: Client) => (
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => handleView(row)}
                        className="p-2 hover:bg-blue-50 rounded-lg transition-colors"
                        title="Ver detalles"
                    >
                        <Eye className="w-4 h-4 text-blue-600" />
                    </button>
                    <button
                        onClick={() => handleEdit(row)}
                        className="p-2 hover:bg-amber-50 rounded-lg transition-colors"
                        title="Editar"
                    >
                        <Edit2 className="w-4 h-4 text-amber-600" />
                    </button>
                </div>
            )
        }
    ];

    return (
        <div>
            <div className="flex items-center gap-3 mb-8">
                <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                    <Users className="w-8 h-8 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-gray-900">Clientes</h2>
                    <p className="text-gray-500">Gestión de clientes y cuenta corriente</p>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={clients}
                onAdd={handleAdd}
                addButtonText="Agregar Cliente"
                emptyMessage="No hay clientes registrados"
            />

            {/* Modal Crear/Editar */}
            <Modal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                title={editingClient ? 'Editar Cliente' : 'Nuevo Cliente'}
            >
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-semibold text-gray-700 mb-2">
                            Nombre Completo *
                        </label>
                        <input
                            type="text"
                            value={formData.nombre}
                            onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                            className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            required
                        />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">
                                CUIT/DNI
                            </label>
                            <input
                                type="text"
                                value={formData.cuit}
                                onChange={(e) => setFormData({ ...formData, cuit: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">
                                Tipo de Cliente
                            </label>
                            <select
                                value={formData.descripcion}
                                onChange={(e) => setFormData({ ...formData, descripcion: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            >
                                <option value="CF">Consumidor Final</option>
                                <option value="Revendedor">Revendedor</option>
                                <option value="Corralón">Corralón</option>
                            </select>
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-semibold text-gray-700 mb-2">
                            Tipo Fiscal
                        </label>
                        <select
                            value={formData.tipo_fiscal}
                            onChange={(e) => setFormData({ ...formData, tipo_fiscal: e.target.value })}
                            className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                        >
                            <option value="consumidor_final">Consumidor Final</option>
                            <option value="resp_inscripto">Responsable Inscripto</option>
                        </select>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">
                                Teléfono
                            </label>
                            <input
                                type="tel"
                                value={formData.telefono}
                                onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">
                                Email
                            </label>
                            <input
                                type="email"
                                value={formData.email}
                                onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            />
                        </div>
                    </div>

                    <div className="flex justify-end gap-3 mt-6">
                        <button
                            type="button"
                            onClick={() => setIsModalOpen(false)}
                            className="px-6 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                            Cancelar
                        </button>
                        <button
                            type="submit"
                            className="px-6 py-2 bg-primary text-white rounded-lg hover:bg-opacity-90 transition-colors"
                        >
                            {editingClient ? 'Guardar Cambios' : 'Crear Cliente'}
                        </button>
                    </div>
                </form>
            </Modal>

            {/* Modal Ver Detalles */}
            <Modal
                isOpen={isViewModalOpen}
                onClose={() => setIsViewModalOpen(false)}
                title="Detalles del Cliente"
                size="lg"
            >
                {viewingClient && (
                    <div className="space-y-6">
                        {/* Info del Cliente */}
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <p className="text-sm text-gray-500 mb-1">Nombre</p>
                                <p className="font-semibold">{viewingClient.nombre}</p>
                            </div>
                            <div>
                                <p className="text-sm text-gray-500 mb-1">CUIT/DNI</p>
                                <p className="font-semibold">{viewingClient.cuit || '-'}</p>
                            </div>
                            <div>
                                <p className="text-sm text-gray-500 mb-1">Tipo</p>
                                <p className="font-semibold">{viewingClient.descripcion}</p>
                            </div>
                            <div>
                                <p className="text-sm text-gray-500 mb-1">Tipo Fiscal</p>
                                <p className="font-semibold">
                                    {viewingClient.tipo_fiscal === 'resp_inscripto' ? 'Responsable Inscripto' : 'Consumidor Final'}
                                </p>
                            </div>
                            <div>
                                <p className="text-sm text-gray-500 mb-1">Teléfono</p>
                                <p className="font-semibold">{viewingClient.telefono || '-'}</p>
                            </div>
                            <div>
                                <p className="text-sm text-gray-500 mb-1">Email</p>
                                <p className="font-semibold">{viewingClient.email || '-'}</p>
                            </div>
                        </div>

                        {/* Saldo Cuenta Corriente */}
                        <div className="bg-gray-50 rounded-xl p-6">
                            <div className="flex items-center gap-3 mb-4">
                                <DollarSign className="w-6 h-6 text-primary" />
                                <h3 className="text-lg font-bold">Cuenta Corriente</h3>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-gray-600">Saldo:</span>
                                <span className={`text-2xl font-bold ${(viewingClient.saldo_cuenta_corriente || 0) > 0 ? 'text-red-600' : 'text-green-600'}`}>
                                    {formatMoney(viewingClient.saldo_cuenta_corriente || 0)}
                                </span>
                            </div>
                        </div>

                        <div className="flex justify-end">
                            <button
                                onClick={() => setIsViewModalOpen(false)}
                                className="px-6 py-2 bg-gray-200 rounded-lg hover:bg-gray-300 transition-colors"
                            >
                                Cerrar
                            </button>
                        </div>
                    </div>
                )}
            </Modal>
        </div>
    );
};

export default Clientes;
