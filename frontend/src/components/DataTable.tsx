import { Search, Plus } from 'lucide-react';

interface Column {
    key: string;
    label: string;
    render?: (value: any, row: any) => React.ReactNode;
}

interface DataTableProps {
    columns: Column[];
    data: any[];
    onAdd?: () => void;
    onSearch?: (query: string) => void;
    addButtonText?: string;
    emptyMessage?: string;
}

const DataTable = ({
    columns,
    data,
    onAdd,
    onSearch,
    addButtonText = 'Agregar',
    emptyMessage = 'No hay datos para mostrar'
}: DataTableProps) => {
    return (
        <div className="bg-card rounded-2xl p-6 shadow-sm border border-sidebar-hover">
            {/* Header with Search and Add Button */}
            <div className="flex items-center justify-between mb-6">
                {onSearch && (
                    <div className="relative flex-1 max-w-md">
                        <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-text-secondary" />
                        <input
                            type="text"
                            placeholder="Buscar..."
                            className="w-full pl-10 pr-4 py-2 bg-background border border-sidebar-hover rounded-lg text-text-primary focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent placeholder-text-muted"
                            onChange={(e) => onSearch(e.target.value)}
                        />
                    </div>
                )}

                {onAdd && (
                    <button
                        onClick={onAdd}
                        className="ml-4 flex items-center gap-2 px-4 py-2 bg-primary text-white rounded-lg hover:bg-opacity-90 transition-colors"
                    >
                        <Plus className="w-5 h-5" />
                        {addButtonText}
                    </button>
                )}
            </div>

            {/* Table */}
            <div className="overflow-x-auto">
                <table className="w-full">
                    <thead>
                        <tr className="border-b border-sidebar-hover">
                            {columns.map((col) => (
                                <th key={col.key} className="text-left py-3 px-4 text-sm font-semibold text-text-secondary">
                                    {col.label}
                                </th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {data.length === 0 ? (
                            <tr>
                                <td colSpan={columns.length} className="text-center py-12 text-text-muted">
                                    {emptyMessage}
                                </td>
                            </tr>
                        ) : (
                            data.map((row, rowIndex) => (
                                <tr key={rowIndex} className="border-b border-sidebar-hover hover:bg-sidebar-hover transition-colors">
                                    {columns.map((col) => (
                                        <td key={col.key} className="py-3 px-4 text-sm text-text-primary">
                                            {col.render ? col.render(row[col.key], row) : row[col.key]}
                                        </td>
                                    ))}
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
};

export default DataTable;
