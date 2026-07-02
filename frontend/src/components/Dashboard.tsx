import React from 'react';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from 'recharts';

interface DashboardProps {
  stats?: {
    verificationsToday: number;
    successRate: number;
    avgVerificationTime: number;
    deepfakeBlocked: number;
    activeDids: number;
    recentLogs: { time: string; event: string; did: string }[];
  };
}

const defaultStats = {
  verificationsToday: 1287,
  successRate: 94.2,
  avgVerificationTime: 2.3,
  deepfakeBlocked: 45,
  activeDids: 8934,
  recentLogs: [
    { time: '10:32:11', event: 'VERIFIED', did: 'did:tabiy:...a1b' },
    { time: '10:31:05', event: 'SANITY_FAIL', did: 'did:tabiy:...c2d' },
    { time: '10:30:22', event: 'REJECTED', did: 'did:tabiy:...e3f' },
  ],
};

export const Dashboard: React.FC<DashboardProps> = ({ stats = defaultStats }) => {
  const pieData = [
    { name: 'Success', value: stats.successRate },
    { name: 'Failed', value: 100 - stats.successRate },
  ];
  const COLORS = ['#10b981', '#ef4444'];

  return (
    <div className="p-6 bg-gray-50 dark:bg-gray-900 min-h-screen">
      <h1 className="text-3xl font-bold mb-6 text-gray-800 dark:text-white">Tabiy ID Dashboard</h1>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
        <StatCard title="Verifications Today" value={stats.verificationsToday.toLocaleString()} />
        <StatCard title="Success Rate" value={`${stats.successRate}%`} />
        <StatCard title="Avg Time" value={`${stats.avgVerificationTime}s`} />
        <StatCard title="Deepfakes Blocked" value={stats.deepfakeBlocked} />
        <StatCard title="Active DIDs" value={stats.activeDids.toLocaleString()} />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
        <div className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow">
          <h2 className="text-xl font-semibold mb-4">Success Distribution</h2>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie data={pieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} dataKey="value">
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow">
          <h2 className="text-xl font-semibold mb-4">Verification Time (s)</h2>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={[{ name: 'Avg', time: stats.avgVerificationTime }]}>
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="time" fill="#3b82f6" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow">
        <h2 className="text-xl font-semibold mb-4">Recent Audit Logs</h2>
        <table className="w-full text-left">
          <thead>
            <tr>
              <th className="pb-2">Time</th>
              <th className="pb-2">Event</th>
              <th className="pb-2">DID</th>
            </tr>
          </thead>
          <tbody>
            {stats.recentLogs.map((log, i) => (
              <tr key={i} className="border-t">
                <td className="py-2">{log.time}</td>
                <td className="py-2">
                  <span className={`px-2 py-1 text-xs rounded ${log.event === 'VERIFIED' ? 'bg-green-100 text-green-800' : log.event.includes('FAIL') ? 'bg-red-100 text-red-800' : 'bg-yellow-100 text-yellow-800'}`}>
                    {log.event}
                  </span>
                </td>
                <td className="py-2 text-sm">{log.did}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

const StatCard = ({ title, value }: { title: string; value: string }) => (
  <div className="bg-white dark:bg-gray-800 p-4 rounded-xl shadow">
    <p className="text-sm text-gray-500">{title}</p>
    <p className="text-2xl font-bold">{value}</p>
  </div>
);
