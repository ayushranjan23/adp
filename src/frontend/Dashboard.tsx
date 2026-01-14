import React, { useEffect, useState } from 'react';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { fetchMetrics, fetchProcessingStats } from './services/api';

/**
 * Main Dashboard Component
 * 
 * Displays real-time metrics and analytics from the data pipeline.
 * Shows charts for data processing, quality metrics, and performance.
 */
export const Dashboard: React.FC = () => {
  const [metrics, setMetrics] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        const [metricsData, statsData] = await Promise.all([
          fetchMetrics(),
          fetchProcessingStats()
        ]);
        
        setMetrics(metricsData);
        setStats(statsData);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };

    loadData();
    const interval = setInterval(loadData, 30000); // Refresh every 30s
    
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="flex justify-center items-center h-screen">Loading...</div>;
  }

  if (error) {
    return <div className="text-red-600 p-4">Error: {error}</div>;
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-4xl font-bold mb-8">Data Pipeline Dashboard</h1>
      
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <StatCard 
          title="Total Records" 
          value={stats?.totalRecords || 0}
          icon="📊"
        />
        <StatCard 
          title="Processing Rate" 
          value={`${stats?.processingRate || 0}/sec`}
          icon="⚡"
        />
        <StatCard 
          title="Data Quality" 
          value={`${stats?.qualityScore || 0}%`}
          icon="✓"
        />
        <StatCard 
          title="Uptime" 
          value="99.9%"
          icon="🟢"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Processing Metrics Chart */}
        <ChartCard title="Processing Metrics Over Time">
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="timestamp" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="recordCount" stroke="#3b82f6" />
            </LineChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Quality Score Chart */}
        <ChartCard title="Data Quality Trends">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="timestamp" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="qualityScore" fill="#10b981" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Category Distribution */}
        <ChartCard title="Category Distribution">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={stats?.categoryBreakdown || []}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={80}
                label
              >
                {stats?.categoryBreakdown?.map((entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Performance Metrics */}
        <ChartCard title="Lambda Performance">
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={stats?.lambdaMetrics || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="duration" fill="#f59e0b" />
              <Bar dataKey="errors" fill="#ef4444" />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>
    </div>
  );
};

/**
 * StatCard Component - Displays a single metric
 */
const StatCard: React.FC<{ title: string; value: string | number; icon: string }> = ({
  title,
  value,
  icon
}) => (
  <div className="bg-white rounded-lg shadow p-6">
    <div className="flex items-center justify-between">
      <div>
        <p className="text-gray-600 text-sm">{title}</p>
        <p className="text-3xl font-bold mt-2">{value}</p>
      </div>
      <div className="text-4xl">{icon}</div>
    </div>
  </div>
);

/**
 * ChartCard Component - Wrapper for chart containers
 */
const ChartCard: React.FC<{ title: string; children: React.ReactNode }> = ({
  title,
  children
}) => (
  <div className="bg-white rounded-lg shadow p-6">
    <h2 className="text-xl font-semibold mb-4">{title}</h2>
    {children}
  </div>
);

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6'];

export default Dashboard;
