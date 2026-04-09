import { TrendingUp, TrendingDown } from 'lucide-react';

interface StatCardProps {
    title: string;
    value: string | number;
    change?: number;
    icon?: React.ReactNode;
    colorClass?: string;
}

const StatCard = ({ title, value, change, icon, colorClass = 'bg-primary' }: StatCardProps) => {
    const isPositive = change ? change >= 0 : true;

    return (
        <div className="bg-card rounded-2xl p-6 shadow-sm hover:shadow-md transition-shadow border border-sidebar-hover">
            <div className="flex items-start justify-between mb-4">
                <div className="flex-1">
                    <p className="text-text-secondary text-sm font-medium mb-2">{title}</p>
                    <h3 className="text-3xl font-bold text-text-primary">{value}</h3>
                </div>
                {icon && (
                    <div className={`${colorClass} p-3 rounded-xl text-white`}>
                        {icon}
                    </div>
                )}
            </div>

            {change !== undefined && (
                <div className="flex items-center gap-1">
                    {isPositive ? (
                        <TrendingUp className="w-4 h-4 text-green-500" />
                    ) : (
                        <TrendingDown className="w-4 h-4 text-red-500" />
                    )}
                    <span className={`text-sm font-medium ${isPositive ? 'text-green-500' : 'text-red-500'}`}>
                        {Math.abs(change)}%
                    </span>
                    <span className="text-sm text-gray-500 ml-1">vs. ayer</span>
                </div>
            )}
        </div>
    );
};

export default StatCard;
