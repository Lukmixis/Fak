import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import Modal from '../components/Modal';
import { ShoppingCart, Calendar, DollarSign, Plus, X } from 'lucide-react';

interface Product {
    codigo: string;
    nombre: string;
    costo_neto: number;
    unidad_preferente: string;
    unidad_alternativa?: string;
    factor_conversion?: number;
}

interface Client {
    id: number;
    nombre: string;
    condicion_iva?: string;
}

interface VentaItem {
    producto_codigo: string;
    cantidad: number;
    precio_unitario: number;
    unidad: string;
    factor: number;
}

interface Venta {
    id: number;
    fecha: string;
    tipo_venta: string;
    tipo_factura?: string;
    metodo_pago: string;
    total: number;
    ganancia_neta: number;
    entregado: string;
    items?: VentaItem[];
    cliente_id?: number;
    cliente_nombre?: string;
}

const VentasCompleta = () => {
    const [ventas, setVentas] = useState<Venta[]>([]);
    const [products, setProducts] = useState<Product[]>([]);
    const [clients, setClients] = useState<Client[]>([]);
    const [isModalOpen, setIsModalOpen] = useState(false);

    // Form States
    const [items, setItems] = useState<VentaItem[]>([{ producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '', factor: 1 }]);
    const [formData, setFormData] = useState<{
        tipo_venta: string;
        tipo_factura: string;
        cliente_id: string | number;
        entregado: string;
        metodo_pago: string;
    }>({
        tipo_venta: 'mostrador_iva', // 'mostrador_iva' | 'mostrador_sin_iva' | 'mercadolibre'
        tipo_factura: 'A', // 'A' | 'B'
        cliente_id: '', // Changed to string/number for select handling
        entregado: 'entregado', // 'entregado' | 'acopio'
        metodo_pago: 'efectivo',
    });

    const [stats, setStats] = useState({
        total_hoy: 0,
        ganancia_hoy: 0,
        cantidad: 0
    });

    useEffect(() => {
        loadVentas();
        loadProducts();
        loadClients();
        loadStats();
    }, []);

    const loadVentas = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/ventas');
            const data = await response.json();
            setVentas(data);
        } catch (error) {
            console.error('Error loading ventas:', error);
        }
    };

    const loadProducts = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/productos');
            const data = await response.json();
            setProducts(data);
        } catch (error) {
            console.error('Error loading products:', error);
        }
    };

    const loadClients = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/clientes');
            const data = await response.json();
            setClients(data);
        } catch (error) {
            console.error('Error loading clients:', error);
        }
    };

    const loadStats = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/ventas/hoy/resumen');
            const data = await response.json();
            setStats({
                total_hoy: data.total_facturado || 0,
                ganancia_hoy: data.ganancia_neta || 0,
                cantidad: data.cantidad_ventas || 0
            });
        } catch (error) {
            console.error('Error loading stats:', error);
        }
    };

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleItemChange = (index: number, field: keyof VentaItem, value: any) => {
        const newItems = [...items];
        const item = newItems[index];

        if (field === 'producto_codigo') {
            const product = products.find(p => p.codigo === value);
            if (product) {
                item.producto_codigo = value;
                item.unidad = product.unidad_preferente;
                item.factor = 1.0;
                // Suggest a price (can be edited)
                item.precio_unitario = product.costo_neto * 1.5; // Example markup, logic requires user input usually
            }
        } else if (field === 'unidad') {
            const product = products.find(p => p.codigo === item.producto_codigo);
            if (product) {
                item.unidad = value;
                item.factor = value === product.unidad_alternativa ? (product.factor_conversion || 1) : 1;
            }
        } else {
            (item as any)[field] = value;
        }

        setItems(newItems);
    };

    const addItem = () => {
        setItems([...items, { producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '', factor: 1 }]);
    };

    const removeItem = (index: number) => {
        if (items.length > 1) {
            setItems(items.filter((_, i) => i !== index));
        }
    };

    const calculateItemSubtotal = (item: VentaItem) => {
        const rawSubtotal = item.cantidad * item.precio_unitario; // Cant * Precio Ingresado

        // Reglas de negocio del usuario:
        // Si es Mostrador con IVA y Factura A: El usuario carga el neto -> Subtotal = Neto
        // Si es Mostrador con IVA y Factura B: El usuario carga el final -> Subtotal = Final
        // El ajuste de IVA se hace en el backend o en el total visual

        return rawSubtotal;
    };

    const calculateTotal = () => {
        const subtotalSum = items.reduce((sum, item) => sum + calculateItemSubtotal(item), 0);

        if (formData.tipo_venta === 'mostrador_iva') {
            if (formData.tipo_factura === 'A') {
                // Si es A, input es neto, sumamos IVA 21% al final
                return subtotalSum * 1.21;
            } else {
                // Si es B, input es final, el total es la suma directa
                return subtotalSum;
            }
        }

        return subtotalSum;
    };

    const formatMoney = (value: number) => {
        return new Intl.NumberFormat('es-AR', {
            style: 'currency',
            currency: 'ARS',
            minimumFractionDigits: 2
        }).format(value);
    };

    const handleSubmit = async () => {
        if (!formData.tipo_venta) {
            alert('Seleccione un tipo de venta');
            return;
        }

        // Prepare payload according to backend expectations
        // Backend handles stock deduction and balance updates

        try {
            const payload = {
                fecha: new Date().toISOString(),
                tipo_venta: formData.tipo_venta,
                tipo_factura: formData.tipo_venta === 'mostrador_iva' ? formData.tipo_factura : null,
                cliente_id: formData.cliente_id ? Number(formData.cliente_id) : null,
                metodo_pago: formData.metodo_pago,
                entregado: formData.entregado, // 'entregado' | 'acopio'
                items: items.map(item => ({
                    producto_codigo: item.producto_codigo,
                    cantidad: item.cantidad,
                    unidad: item.unidad,
                    precio_unitario: item.precio_unitario // We send the entered price
                }))
            };

            const response = await fetch('http://localhost:8000/api/ventas', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(payload)
            });

            if (response.ok) {
                setIsModalOpen(false);
                loadVentas();
                loadStats();
                // Reset form
                setItems([{ producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '', factor: 1 }]);
                setFormData({
                    tipo_venta: 'mostrador_iva',
                    tipo_factura: 'A',
                    cliente_id: '',
                    entregado: 'entregado',
                    metodo_pago: 'efectivo'
                });
            } else {
                const errData = await response.json();
                alert('Error al guardar venta: ' + (errData.detail || 'Error desconocido'));
            }
        } catch (error) {
            console.error('Error creating venta:', error);
            alert('Error de conexión al guardar la venta');
        }
    };

    const columns = [
        { key: 'fecha', label: 'Fecha', render: (val: string) => new Date(val).toLocaleDateString() },
        { key: 'tipo_venta', label: 'Tipo' },
        { key: 'cliente_nombre', label: 'Cliente', render: (val: string) => val || '-' },
        {
            key: 'entregado',
            label: 'Estado',
            render: (val: string) => (
                <span className={`px-2 py-1 rounded-full text-xs font-semibold ${val === 'entregado' ? 'bg-green-900/30 text-green-400 border border-green-800' : 'bg-amber-900/30 text-amber-400 border border-amber-800'
                    }`}>
                    {val?.toUpperCase()}
                </span>
            )
        },
        {
            key: 'total',
            label: 'Total',
            render: (val: number) => formatMoney(val)
        },
        {
            key: 'actions',
            label: 'Acciones',
            render: () => (
                <button title="Ver Detalle (Implementar)" className="p-1 hover:bg-sidebar-hover rounded text-text-secondary">
                    <DollarSign className="w-4 h-4" />
                </button>
            )
        }
    ];

    return (
        <div>
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-card p-6 rounded-2xl shadow-sm border border-sidebar-hover">
                    <div className="flex justify-between items-start">
                        <div>
                            <p className="text-text-secondary text-sm font-medium">Ventas Hoy</p>
                            <h3 className="text-2xl font-bold text-text-primary mt-2">{formatMoney(stats.total_hoy)}</h3>
                        </div>
                        <div className="bg-primary p-3 rounded-xl text-white">
                            <DollarSign className="w-6 h-6" />
                        </div>
                    </div>
                </div>

                <div className="bg-card p-6 rounded-2xl shadow-sm border border-sidebar-hover">
                    <div className="flex justify-between items-start">
                        <div>
                            <p className="text-text-secondary text-sm font-medium">Ganancia Hoy</p>
                            <h3 className="text-2xl font-bold text-green-500 mt-2">{formatMoney(stats.ganancia_hoy)}</h3>
                        </div>
                        <div className="bg-green-600 p-3 rounded-xl text-white">
                            <ShoppingCart className="w-6 h-6" />
                        </div>
                    </div>
                </div>

                <div className="bg-card p-6 rounded-2xl shadow-sm border border-sidebar-hover">
                    <div className="flex justify-between items-start">
                        <div>
                            <p className="text-text-secondary text-sm font-medium">Operaciones</p>
                            <h3 className="text-2xl font-bold text-amber-500 mt-2">{stats.cantidad}</h3>
                        </div>
                        <div className="bg-amber-600 p-3 rounded-xl text-white">
                            <Calendar className="w-6 h-6" />
                        </div>
                    </div>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={ventas}
                onAdd={() => setIsModalOpen(true)}
                addButtonText="Nueva Venta"
                onSearch={(q) => console.log(q)} // TODO: Implement search
                emptyMessage="No hay ventas registradas"
            />

            <Modal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                title="Nueva Venta"
                size="xl"
            >
                <div className="space-y-6">
                    {/* Header Fields - Dark Theme */}
                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-text-secondary mb-1">Tipo de Venta</label>
                            <select
                                name="tipo_venta"
                                value={formData.tipo_venta}
                                onChange={handleInputChange}
                                className="w-full bg-background border border-sidebar-hover text-text-primary rounded-lg p-2.5 focus:border-primary focus:ring-1 focus:ring-primary"
                            >
                                <option value="mostrador_iva">Mostrador con IVA</option>
                                <option value="mostrador_sin_iva">Mostrador sin IVA</option>
                                <option value="mercadolibre">Mercado Libre</option>
                            </select>
                        </div>

                        {formData.tipo_venta === 'mostrador_iva' && (
                            <div>
                                <label className="block text-sm font-medium text-text-secondary mb-1">Tipo de Factura</label>
                                <select
                                    name="tipo_factura"
                                    value={formData.tipo_factura}
                                    onChange={handleInputChange}
                                    className="w-full bg-background border border-sidebar-hover text-text-primary rounded-lg p-2.5 focus:border-primary focus:ring-1 focus:ring-primary"
                                >
                                    <option value="A">Factura A (Neto)</option>
                                    <option value="B">Factura B (Final)</option>
                                </select>
                            </div>
                        )}

                        <div>
                            <label className="block text-sm font-medium text-text-secondary mb-1">Cliente</label>
                            <select
                                name="cliente_id"
                                value={formData.cliente_id}
                                onChange={handleInputChange}
                                className="w-full bg-background border border-sidebar-hover text-text-primary rounded-lg p-2.5 focus:border-primary focus:ring-1 focus:ring-primary"
                            >
                                <option value="">Consumidor Final / Sin Cliente</option>
                                {clients.map(client => (
                                    <option key={client.id} value={client.id}>{client.nombre}</option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-medium text-text-secondary mb-1">Estado Entrega</label>
                            <select
                                name="entregado"
                                value={formData.entregado}
                                onChange={handleInputChange}
                                className="w-full bg-background border border-sidebar-hover text-text-primary rounded-lg p-2.5 focus:border-primary focus:ring-1 focus:ring-primary"
                            >
                                <option value="entregado">Entregado</option>
                                <option value="acopio">Acopio (Pendiente de retiro)</option>
                            </select>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                        <div>
                            <label className="block text-sm font-medium text-text-secondary mb-1">Método de Pago</label>
                            <select
                                name="metodo_pago"
                                value={formData.metodo_pago}
                                onChange={handleInputChange}
                                className="w-full bg-background border border-sidebar-hover text-text-primary rounded-lg p-2.5 focus:border-primary focus:ring-1 focus:ring-primary"
                            >
                                <option value="efectivo">Efectivo</option>
                                <option value="transferencia">Transferencia</option>
                                <option value="cheque">Cheque</option>
                                <option value="cc">Cuenta Corriente</option>
                            </select>
                        </div>
                    </div>

                    {/* Items Table */}
                    <div className="bg-background rounded-xl p-4 border border-sidebar-hover overflow-x-auto">
                        <table className="w-full min-w-[600px]">
                            <thead>
                                <tr className="text-left text-xs font-semibold text-text-secondary uppercase tracking-wider">
                                    <th className="pb-3 w-[40%]">Producto</th>
                                    <th className="pb-3 w-[15%]">Unidad</th>
                                    <th className="pb-3 w-[15%]">Cant.</th>
                                    <th className="pb-3 w-[15%]">
                                        {formData.tipo_venta === 'mostrador_iva' && formData.tipo_factura === 'A' ? 'Precio Neto' : 'Precio Final'}
                                    </th>
                                    <th className="pb-3 w-[10%] text-right">Subtotal</th>
                                    <th className="pb-3 w-[5%]"></th>
                                </tr>
                            </thead>
                            <tbody className="space-y-2">
                                {items.map((item, index) => (
                                    <tr key={index} className="group">
                                        <td className="py-2 pr-2">
                                            <select
                                                value={item.producto_codigo}
                                                onChange={(e) => handleItemChange(index, 'producto_codigo', e.target.value)}
                                                className="w-full bg-card border border-sidebar-hover text-text-primary rounded-lg p-2 focus:border-primary focus:ring-1 focus:ring-primary"
                                            >
                                                <option value="">Seleccionar producto...</option>
                                                {products.map(p => (
                                                    <option key={p.codigo} value={p.codigo}>{p.nombre}</option>
                                                ))}
                                            </select>
                                        </td>
                                        <td className="py-2 pr-2">
                                            {item.producto_codigo ? (
                                                <select
                                                    value={item.unidad}
                                                    onChange={(e) => handleItemChange(index, 'unidad', e.target.value)}
                                                    className="w-full bg-card border border-sidebar-hover text-text-primary rounded-lg p-2 text-sm"
                                                >
                                                    {(() => {
                                                        const p = products.find(prod => prod.codigo === item.producto_codigo);
                                                        if (!p) return <option>-</option>;
                                                        return (
                                                            <>
                                                                <option value={p.unidad_preferente}>{p.unidad_preferente}</option>
                                                                {p.unidad_alternativa && (
                                                                    <option value={p.unidad_alternativa}>{p.unidad_alternativa}</option>
                                                                )}
                                                            </>
                                                        );
                                                    })()}
                                                </select>
                                            ) : (
                                                <span className="text-text-muted">-</span>
                                            )}
                                        </td>
                                        <td className="py-2 pr-2">
                                            <input
                                                type="number"
                                                min="0.1"
                                                step="0.1"
                                                value={item.cantidad}
                                                onChange={(e) => handleItemChange(index, 'cantidad', parseFloat(e.target.value))}
                                                className="w-full bg-card border border-sidebar-hover text-text-primary rounded-lg p-2 focus:border-primary focus:ring-1 focus:ring-primary"
                                            />
                                        </td>
                                        <td className="py-2 pr-2">
                                            <input
                                                type="number"
                                                min="0"
                                                step="0.01"
                                                value={item.precio_unitario}
                                                onChange={(e) => handleItemChange(index, 'precio_unitario', parseFloat(e.target.value))}
                                                className="w-full bg-card border border-sidebar-hover text-text-primary rounded-lg p-2 focus:border-primary focus:ring-1 focus:ring-primary"
                                            />
                                        </td>
                                        <td className="py-2 text-right font-medium text-text-primary">
                                            {formatMoney(calculateItemSubtotal(item))}
                                        </td>
                                        <td className="py-2 text-center">
                                            <button
                                                onClick={() => removeItem(index)}
                                                className="p-1 hover:bg-red-900/30 text-red-400 rounded transition-colors"
                                            >
                                                <X className="w-4 h-4" />
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>

                        <div className="mt-4">
                            <button
                                onClick={addItem}
                                className="flex items-center gap-2 text-sm text-secondary hover:text-secondary-dark font-medium px-2 py-1 rounded"
                            >
                                <Plus className="w-4 h-4" />
                                Agregar Producto
                            </button>
                        </div>
                    </div>

                    {/* Footer / Totals */}
                    <div className="flex flex-col items-end gap-2 pt-4 border-t border-sidebar-hover">
                        {formData.tipo_venta === 'mostrador_iva' && formData.tipo_factura === 'A' && (
                            <>
                                <div className="flex justify-between w-64 text-text-secondary">
                                    <span>Subtotal Neto:</span>
                                    <span>{formatMoney(items.reduce((sum, item) => sum + calculateItemSubtotal(item), 0))}</span>
                                </div>
                                <div className="flex justify-between w-64 text-text-secondary">
                                    <span>IVA (21%):</span>
                                    <span>{formatMoney(items.reduce((sum, item) => sum + calculateItemSubtotal(item), 0) * 0.21)}</span>
                                </div>
                            </>
                        )}

                        <div className="flex justify-between w-64 text-xl font-bold text-text-primary">
                            <span>Total:</span>
                            <span className="text-secondary">{formatMoney(calculateTotal())}</span>
                        </div>
                    </div>

                    <div className="flex justify-end gap-4 mt-6">
                        <button
                            onClick={() => setIsModalOpen(false)}
                            className="px-4 py-2 text-text-secondary hover:text-text-primary transition-colors hover:bg-sidebar-hover rounded-lg border border-transparent hover:border-sidebar-hover"
                        >
                            Cancelar
                        </button>
                        <button
                            onClick={handleSubmit}
                            className="px-6 py-2 bg-primary hover:bg-primary-dark text-white rounded-lg font-medium shadow-lg shadow-primary/20 transition-all hover:translate-y-[-2px]"
                        >
                            Guardar Venta
                        </button>
                    </div>
                </div>
            </Modal>
        </div>
    );
};

export default VentasCompleta;
