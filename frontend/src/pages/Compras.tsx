import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import Modal from '../components/Modal';
import { Package, Calendar, Plus, X, Trash2, Eye, Edit2 } from 'lucide-react';

interface Product {
    codigo: string;
    nombre: string;
    costo_neto: number;
    unidad_preferente: string;
    unidad_alternativa?: string;
    factor_conversion?: number;
}

interface Proveedor {
    id: number;
    razon_social: string;
}

interface CompraItem {
    producto_codigo: string;
    cantidad: number;
    precio_unitario: number;
    unidad: string;
}

interface Compra {
    id: number;
    fecha: string;
    tipo_compra: string;
    proveedor: string; // Keep this for table display (mapped to Razon Social in backend or handled in render)
    proveedor_id: number; // Added
    costo_total: number;
    pagada: boolean;
    fecha_vencimiento: string;
    items: any[]; // Added for populating form
}

const ComprasCompleta = () => {
    const [compras, setCompras] = useState<Compra[]>([]);
    const [products, setProducts] = useState<Product[]>([]);
    const [proveedores, setProveedores] = useState<Proveedor[]>([]);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [items, setItems] = useState<CompraItem[]>([{ producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '' }]);

    const [formData, setFormData] = useState({
        tipo_compra: 'c1' as string,
        proveedor_id: null as number | null,
        fecha_vencimiento: '' as string,
        pagada: false,
        forma_pago: 'efectivo' as string
    });

    const [viewMode, setViewMode] = useState(false);
    const [editId, setEditId] = useState<number | null>(null);

    useEffect(() => {
        loadCompras();
        loadProducts();
        loadProveedores();
    }, []);

    const loadCompras = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/compras');
            const data = await response.json();
            setCompras(data);
        } catch (error) {
            console.error('Error loading compras:', error);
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

    const handleAddItem = () => {
        setItems([...items, { producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '' }]);
    };

    const handleRemoveItem = (index: number) => {
        setItems(items.filter((_, i) => i !== index));
    };

    const handleItemChange = (index: number, field: string, value: any) => {
        const newItems = [...items];
        newItems[index] = { ...newItems[index], [field]: value };

        if (field === 'producto_codigo') {
            const product = products.find(p => p.codigo === value);
            if (product) {
                newItems[index].unidad = product.unidad_preferente;
                newItems[index].precio_unitario = product.costo_neto;
            } else {
                newItems[index].unidad = '';
                newItems[index].precio_unitario = 0;
            }
        }

        setItems(newItems);
    };

    const calculateTotal = () => {
        return items.reduce((sum, item) => sum + (item.cantidad * item.precio_unitario), 0);
    };

    const handleView = (compra: Compra) => {
        setViewMode(true);
        setEditId(null);
        populateForm(compra);
        setIsModalOpen(true);
    };

    const handleEdit = (compra: Compra) => {
        setViewMode(false);
        setEditId(compra.id);
        populateForm(compra);
        setIsModalOpen(true);
    };

    const populateForm = (compra: Compra) => {
        setFormData({
            tipo_compra: compra.tipo_compra || 'c1',
            proveedor_id: compra.proveedor_id,
            fecha_vencimiento: compra.fecha_vencimiento ? compra.fecha_vencimiento.split('T')[0] : '',
            pagada: compra.pagada,
            forma_pago: 'cuenta_corriente' // Default or derive from logic if available
        });

        const mappedItems = compra.items.map((item: any) => ({
            producto_codigo: item.producto_codigo,
            cantidad: item.cantidad,
            unidad: item.unidad || 'unidad', // Fallback
            precio_unitario: item.costo_unitario_neto
        }));
        setItems(mappedItems);
    };

    const resetForm = () => {
        setFormData({
            tipo_compra: 'c1',
            proveedor_id: null,
            fecha_vencimiento: '',
            pagada: false,
            forma_pago: 'efectivo'
        });
        setItems([{ producto_codigo: '', cantidad: 1, precio_unitario: 0, unidad: '' }]);
        setViewMode(false);
        setEditId(null);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        // Si estamos en modo ver, no hacemos nada o cerramos
        if (viewMode) {
            setIsModalOpen(false);
            return;
        }

        const validItems = items.filter(item => item.producto_codigo && item.cantidad > 0 && item.precio_unitario > 0);

        if (validItems.length === 0) {
            alert('Agregue al menos un producto');
            return;
        }

        if (!formData.proveedor_id) {
            alert('Seleccione un proveedor');
            return;
        }

        // Transform items to match backend schema
        const transformedItems = validItems.map(item => {
            const product = products.find(p => p.codigo === item.producto_codigo);
            // Si la unidad seleccionada es la alternativa, usar el factor de conversión
            // Si no, el factor es 1
            const factor = (product && item.unidad === product.unidad_alternativa && product.factor_conversion)
                ? product.factor_conversion
                : 1.0;

            return {
                producto_codigo: item.producto_codigo,
                cantidad: item.cantidad,
                unidad: item.unidad,
                factor: factor,
                costo_unitario_neto: item.precio_unitario
            };
        });

        const data = {
            tipo_compra: formData.tipo_compra,
            proveedor_id: formData.proveedor_id,
            proveedor: null, // This field is not needed for POST/PUT, backend will link by ID
            items: transformedItems,
            tiene_plazo: !!formData.fecha_vencimiento,
            dias_plazo: formData.fecha_vencimiento ? Math.ceil((new Date(formData.fecha_vencimiento).getTime() - new Date().getTime()) / (1000 * 60 * 60 * 24)) : null,
            porcentaje_retencion_iibb: 0,
            porcentaje_retencion_iva: 0,
            observaciones: null,
            pagada: formData.pagada, // Include pagada status
            forma_pago: formData.forma_pago // Include forma_pago
        };

        try {
            const url = editId
                ? `http://localhost:8000/api/compras/${editId}`
                : 'http://localhost:8000/api/compras';
            const method = editId ? 'PUT' : 'POST';

            const response = await fetch(url, {
                method: method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });

            if (!response.ok) {
                const error = await response.json();
                console.error('Error response:', error);
                throw new Error(error.detail || 'Error al guardar');
            }

            setIsModalOpen(false);
            loadCompras();
            resetForm();
            alert('Compra guardada correctamente');
        } catch (error) {
            console.error('Error saving compra:', error);
            alert('Error al guardar la compra: ' + (error as Error).message);
        }
    };

    const handleDelete = async (id: number) => {
        if (!confirm('¿Eliminar esta compra? Se revertirá el stock.')) return;

        try {
            const response = await fetch(`http://localhost:8000/api/compras/${id}`, {
                method: 'DELETE'
            });

            if (!response.ok) throw new Error('Falló al eliminar');

            loadCompras();
            alert('Compra eliminada correctamente');
        } catch (error) {
            console.error('Error deleting compra:', error);
            alert('Error al eliminar');
        }
    };

    const columns = [
        {
            key: 'fecha',
            label: 'Fecha',
            render: (value: string) => new Date(value).toLocaleDateString('es-AR')
        },
        { key: 'proveedor', label: 'Proveedor', render: (val: { razon_social: string }) => val?.razon_social || '-' },
        {
            key: 'tipo_compra',
            label: 'Tipo',
            render: (value: string) => value.toUpperCase()
        },
        {
            key: 'costo_total',
            label: 'Total',
            render: (value: number) => (
                <span className="font-semibold">{formatMoney(value)}</span>
            )
        },
        {
            key: 'pagada',
            label: 'Estado Pago',
            render: (value: boolean) => (
                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${value ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                    }`}>
                    {value ? 'Pagada' : 'Pendiente'}
                </span>
            )
        },
        {
            key: 'fecha_vencimiento',
            label: 'Vencimiento',
            render: (value: string) => value ? new Date(value).toLocaleDateString('es-AR') : '-'
        },
        {
            key: 'actions',
            label: 'Acciones',
            render: (_: any, row: Compra) => (
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => handleView(row)}
                        className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
                        title="Ver detalle"
                    >
                        <Eye className="w-4 h-4 text-gray-600" />
                    </button>
                    <button
                        onClick={() => handleEdit(row)}
                        className="p-2 hover:bg-blue-50 rounded-lg transition-colors"
                        title="Editar"
                    >
                        <Edit2 className="w-4 h-4 text-blue-600" />
                    </button>
                    <button
                        onClick={() => handleDelete(row.id)}
                        className="p-2 hover:bg-red-50 rounded-lg transition-colors"
                        title="Eliminar"
                    >
                        <Trash2 className="w-4 h-4 text-red-600" />
                    </button>
                </div>
            )
        }
    ];

    const totalCompras = compras.reduce((acc, c) => acc + c.costo_total, 0);
    const totalPendiente = compras.filter(c => !c.pagada).reduce((acc, c) => acc + c.costo_total, 0);

    const calculateItemSubtotal = (item: CompraItem) => {
        return item.cantidad * item.precio_unitario;
    };

    return (
        <div>
            <div className="flex items-center justify-between mb-8">
                <div className="flex items-center gap-3">
                    <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                        <Package className="w-8 h-8 text-primary" />
                    </div>
                    <div>
                        <h2 className="text-2xl font-bold text-gray-900">Compras</h2>
                        <p className="text-gray-500">Gestión de compras a proveedores</p>
                    </div>
                </div>
                <button
                    onClick={() => {
                        resetForm();
                        setIsModalOpen(true);
                    }}
                    className="flex items-center gap-2 px-6 py-3 bg-primary text-white rounded-lg hover:bg-opacity-90 transition-colors"
                >
                    <Plus className="w-5 h-5" />
                    Nueva Compra
                </button>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-blue-100 rounded-lg">
                            <Package className="w-6 h-6 text-blue-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Total Compras</p>
                            <p className="text-2xl font-bold">{compras.length}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-green-100 rounded-lg">
                            <Calendar className="w-6 h-6 text-green-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Monto Total</p>
                            <p className="text-2xl font-bold">{formatMoney(totalCompras)}</p>
                        </div>
                    </div>
                </div>

                <div className="bg-card rounded-xl p-6 shadow-sm">
                    <div className="flex items-center gap-3">
                        <div className="p-3 bg-red-100 rounded-lg">
                            <Calendar className="w-6 h-6 text-red-600" />
                        </div>
                        <div>
                            <p className="text-sm text-gray-500">Pendiente de Pago</p>
                            <p className="text-2xl font-bold text-red-600">{formatMoney(totalPendiente)}</p>
                        </div>
                    </div>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={compras}
                emptyMessage="No hay compras registradas"
            />

            {/* Modal Nueva Compra */}
            <Modal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                title={viewMode ? 'Detalle de Compra' : (editId ? 'Editar Compra' : 'Nueva Compra')}
                size="xl"
            >
                <form onSubmit={handleSubmit} className="space-y-6">
                    {/* Cabecera */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Proveedor *</label>
                            <select
                                value={formData.proveedor_id || ''}
                                onChange={(e) => setFormData({ ...formData, proveedor_id: parseInt(e.target.value) })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                required
                                disabled={viewMode}
                            >
                                <option value="">Seleccionar...</option>
                                {proveedores.map(p => (
                                    <option key={p.id} value={p.id}>{p.razon_social}</option>
                                ))}
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Tipo</label>
                            <select
                                value={formData.tipo_compra}
                                onChange={(e) => setFormData({ ...formData, tipo_compra: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                disabled={viewMode}
                            >
                                <option value="c1">C1 (Con IVA y Retenciones)</option>
                                <option value="c2">C2 (Sin IVA)</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Forma de Pago</label>
                            <select
                                value={formData.forma_pago}
                                onChange={(e) => setFormData({ ...formData, forma_pago: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                disabled={viewMode}
                            >
                                <option value="efectivo">Efectivo</option>
                                <option value="transferencia">Transferencia</option>
                                <option value="cheque">Cheque</option>
                                <option value="cuenta_corriente">Cuenta Corriente</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-2">Fecha Venc.</label>
                            <input
                                type="date"
                                value={formData.fecha_vencimiento}
                                onChange={(e) => setFormData({ ...formData, fecha_vencimiento: e.target.value })}
                                className="w-full px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                disabled={viewMode}
                            />
                        </div>
                    </div>

                    <div>
                        <label className="flex items-center gap-2">
                            <input
                                type="checkbox"
                                checked={formData.pagada}
                                onChange={(e) => setFormData({ ...formData, pagada: e.target.checked })}
                                className="w-4 h-4"
                                disabled={viewMode}
                            />
                            <span className="text-sm font-semibold text-gray-700">Marcar como pagada</span>
                        </label>
                    </div>

                    {/* Items */}
                    <div className="bg-gray-50 rounded-xl p-4">
                        <h4 className="font-semibold mb-4">Productos</h4>

                        <div className="space-y-3">
                            {items.map((item, index) => {
                                const product = products.find(p => p.codigo === item.producto_codigo);
                                const hasAlternativeUnit = product?.unidad_alternativa && product?.factor_conversion;

                                return (
                                    <div key={index} className="grid grid-cols-12 gap-3 items-center bg-white p-3 rounded-lg">
                                        <div className="col-span-5">
                                            <select
                                                value={item.producto_codigo}
                                                onChange={(e) => handleItemChange(index, 'producto_codigo', e.target.value)}
                                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                                                required
                                                disabled={viewMode}
                                            >
                                                <option value="">Seleccionar producto...</option>
                                                {products.map(p => (
                                                    <option key={p.codigo} value={p.codigo}>
                                                        {p.codigo} - {p.nombre}
                                                    </option>
                                                ))}
                                            </select>
                                        </div>

                                        <div className="col-span-2">
                                            <select
                                                value={item.unidad}
                                                onChange={(e) => {
                                                    const newItems = [...items];
                                                    newItems[index] = { ...newItems[index], unidad: e.target.value };
                                                    setItems(newItems);
                                                }}
                                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                                                disabled={viewMode || !item.producto_codigo}
                                            >
                                                {product ? (
                                                    <>
                                                        <option value={product.unidad_preferente} data-factor="1">
                                                            {product.unidad_preferente}
                                                        </option>
                                                        {hasAlternativeUnit && (
                                                            <option value={product.unidad_alternativa} data-factor={product.factor_conversion}>
                                                                {product.unidad_alternativa}
                                                            </option>
                                                        )}
                                                    </>
                                                ) : (
                                                    <option value="">-</option>
                                                )}
                                            </select>
                                        </div>

                                        <div className="col-span-2">
                                            <input
                                                type="number"
                                                step="0.01"
                                                value={item.cantidad}
                                                onChange={(e) => handleItemChange(index, 'cantidad', parseFloat(e.target.value))}
                                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                                                placeholder="Cant."
                                                required
                                                disabled={viewMode}
                                            />
                                        </div>

                                        <div className="col-span-2">
                                            <input
                                                type="number"
                                                step="0.01"
                                                value={item.precio_unitario}
                                                onChange={(e) => handleItemChange(index, 'precio_unitario', parseFloat(e.target.value))}
                                                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary"
                                                placeholder="Precio"
                                                required
                                                disabled={viewMode}
                                            />
                                        </div>

                                        <div className="col-span-1 text-right font-semibold text-sm">
                                            {formatMoney(calculateItemSubtotal(item))}
                                        </div>

                                        {!viewMode && (
                                            <div className="col-span-1 text-center">
                                                <button
                                                    type="button"
                                                    onClick={() => handleRemoveItem(index)}
                                                    className="p-2 hover:bg-red-50 rounded-lg transition-colors"
                                                >
                                                    <X className="w-4 h-4 text-red-600" />
                                                </button>
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>

                        {!viewMode && (
                            <button
                                type="button"
                                onClick={handleAddItem}
                                className="mt-3 flex items-center gap-2 px-4 py-2 bg-gray-200 rounded-lg hover:bg-gray-300 transition-colors text-sm"
                            >
                                <Plus className="w-4 h-4" />
                                Agregar Producto
                            </button>
                        )}
                    </div>
                    {/* Total */}
                    <div className="bg-blue-50 rounded-xl p-4 flex justify-between items-center">
                        <span className="text-lg font-semibold">Total:</span>
                        <span className="text-2xl font-bold text-primary">{formatMoney(calculateTotal())}</span>
                    </div>

                    {/* Actions */}
                    <div className="flex justify-end gap-3">
                        <button
                            type="button"
                            onClick={() => setIsModalOpen(false)}
                            className="px-6 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                        >
                            {viewMode ? 'Cerrar' : 'Cancelar'}
                        </button>
                        {!viewMode && (
                            <button
                                type="submit"
                                className="px-6 py-2 bg-primary text-white rounded-lg hover:bg-opacity-90 transition-colors"
                            >
                                {editId ? 'Guardar Cambios' : 'Guardar Compra'}
                            </button>
                        )}
                    </div>
                </form>
            </Modal>
        </div >
    );
};

export default ComprasCompleta;
