import { useEffect, useState } from 'react';
import DataTable from '../components/DataTable';
import Modal from '../components/Modal';
import { Edit2, Trash2, Package } from 'lucide-react';

interface Product {
    codigo: string;
    categoria: string;
    nombre: string;
    unidad_preferente: string;
    unidad_alternativa?: string;
    factor_conversion?: number;
    costo_neto: number;
    inventario_inicial: number;
    stock_actual?: number;
}

const Inventario = () => {
    const [products, setProducts] = useState<Product[]>([]);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [editingProduct, setEditingProduct] = useState<Product | null>(null);
    const [formData, setFormData] = useState<Partial<Product>>({
        codigo: '',
        categoria: '',
        nombre: '',
        unidad_preferente: 'unidad',
        unidad_alternativa: '',
        factor_conversion: undefined,
        costo_neto: 0,
        inventario_inicial: 0
    });

    useEffect(() => {
        loadProducts();
    }, []);

    const loadProducts = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/productos');
            const data = await response.json();
            setProducts(data);
        } catch (error) {
            console.error('Error loading products:', error);
        }
    };

    const handleAdd = () => {
        setEditingProduct(null);
        setFormData({
            codigo: '',
            categoria: '',
            nombre: '',
            unidad_preferente: 'unidad',
            unidad_alternativa: '',
            factor_conversion: undefined,
            costo_neto: 0,
            inventario_inicial: 0
        });
        setIsModalOpen(true);
    };

    const handleEdit = (product: Product) => {
        setEditingProduct(product);
        setFormData(product);
        setIsModalOpen(true);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            const url = editingProduct
                ? `http://localhost:8000/api/productos/${editingProduct.codigo}`
                : 'http://localhost:8000/api/productos';

            const method = editingProduct ? 'PUT' : 'POST';

            await fetch(url, {
                method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });

            setIsModalOpen(false);
            loadProducts();
        } catch (error) {
            console.error('Error saving product:', error);
        }
    };

    const handleDelete = async (codigo: string) => {
        if (!confirm('¿Está seguro de eliminar este producto?')) return;

        try {
            await fetch(`http://localhost:8000/api/productos/${codigo}`, {
                method: 'DELETE'
            });
            loadProducts();
        } catch (error) {
            console.error('Error deleting product:', error);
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
        { key: 'codigo', label: 'Código' },
        { key: 'categoria', label: 'Categoría' },
        { key: 'nombre', label: 'Nombre' },
        {
            key: 'costo_neto',
            label: 'Costo Neto',
            render: (value: number) => formatMoney(value)
        },
        {
            key: 'stock_actual',
            label: 'Stock',
            render: (value: number, row: Product) => (
                <span className={`font-semibold ${value > 10 ? 'text-green-400' : value > 0 ? 'text-amber-400' : 'text-red-400'}`}>
                    {value || row.inventario_inicial} {row.unidad_preferente}
                </span>
            )
        },
        {
            key: 'actions',
            label: 'Acciones',
            render: (_: any, row: Product) => (
                <div className="flex items-center gap-2">
                    <button
                        onClick={() => handleEdit(row)}
                        className="p-2 hover:bg-sidebar-hover rounded-lg transition-colors"
                    >
                        <Edit2 className="w-4 h-4 text-blue-400" />
                    </button>
                    <button
                        onClick={() => handleDelete(row.codigo)}
                        className="p-2 hover:bg-sidebar-hover rounded-lg transition-colors"
                    >
                        <Trash2 className="w-4 h-4 text-red-400" />
                    </button>
                </div>
            )
        }
    ];

    return (
        <div>
            <div className="flex items-center gap-3 mb-8">
                <div className="p-3 bg-primary bg-opacity-10 rounded-xl">
                    <Package className="w-8 h-8 text-primary" />
                </div>
                <div>
                    <h2 className="text-2xl font-bold text-text-primary">Inventario</h2>
                    <p className="text-text-secondary">Gestión de productos y stock</p>
                </div>
            </div>

            <DataTable
                columns={columns}
                data={products}
                onAdd={handleAdd}
                addButtonText="Agregar Producto"
                emptyMessage="No hay productos registrados"
            />

            <Modal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                title={editingProduct ? 'Editar Producto' : 'Nuevo Producto'}
            >
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Código *
                            </label>
                            <input
                                type="text"
                                value={formData.codigo}
                                onChange={(e) => setFormData({ ...formData, codigo: e.target.value })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                required
                                disabled={!!editingProduct}
                            />
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Categoría *
                            </label>
                            <input
                                type="text"
                                value={formData.categoria}
                                onChange={(e) => setFormData({ ...formData, categoria: e.target.value })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                required
                            />
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-semibold text-text-secondary mb-2">
                            Nombre del Producto *
                        </label>
                        <input
                            type="text"
                            value={formData.nombre}
                            onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                            className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            required
                        />
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Unidad Preferente
                            </label>
                            <select
                                value={formData.unidad_preferente}
                                onChange={(e) => setFormData({ ...formData, unidad_preferente: e.target.value })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            >
                                <option value="unidad">Unidad</option>
                                <option value="kg">Kilogramo</option>
                                <option value="metros">Metros</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Costo Neto *
                            </label>
                            <input
                                type="number"
                                step="0.01"
                                value={formData.costo_neto}
                                onChange={(e) => setFormData({ ...formData, costo_neto: parseFloat(e.target.value) })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                                required
                            />
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-4">
                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Unidad Alternativa
                            </label>
                            <select
                                value={formData.unidad_alternativa || ''}
                                onChange={(e) => setFormData({ ...formData, unidad_alternativa: e.target.value })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            >
                                <option value="">- Ninguna -</option>
                                <option value="unidad">Unidad</option>
                                <option value="kg">Kilogramo</option>
                                <option value="metros">Metros</option>
                            </select>
                        </div>

                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Factor Conversión
                            </label>
                            <input
                                type="number"
                                step="0.001"
                                value={formData.factor_conversion || ''}
                                onChange={(e) => setFormData({ ...formData, factor_conversion: parseFloat(e.target.value) })}
                                placeholder="Ej: 1 unidad = X kg"
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            />
                        </div>
                    </div>

                    {!editingProduct && (
                        <div>
                            <label className="block text-sm font-semibold text-text-secondary mb-2">
                                Inventario Inicial
                            </label>
                            <input
                                type="number"
                                step="0.01"
                                value={formData.inventario_inicial}
                                onChange={(e) => setFormData({ ...formData, inventario_inicial: parseFloat(e.target.value) })}
                                className="w-full px-4 py-2 bg-background border border-sidebar-hover text-text-primary rounded-lg focus:outline-none focus:ring-2 focus:ring-primary"
                            />
                        </div>
                    )}

                    <div className="flex justify-end gap-3 mt-6">
                        <button
                            type="button"
                            onClick={() => setIsModalOpen(false)}
                            className="px-6 py-2 border border-sidebar-hover text-text-secondary hover:text-text-primary rounded-lg hover:bg-sidebar-hover transition-colors"
                        >
                            Cancelar
                        </button>
                        <button
                            type="submit"
                            className="px-6 py-2 bg-primary text-white rounded-lg hover:bg-primary-dark transition-colors"
                        >
                            {editingProduct ? 'Guardar Cambios' : 'Crear Producto'}
                        </button>
                    </div>
                </form>
            </Modal>
        </div>
    );
};

export default Inventario;
