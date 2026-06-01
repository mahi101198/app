import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Building2, CreditCard, TrendingUp, Users, Loader2 } from 'lucide-react';
import { LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, PieChart, Pie, Cell, Legend } from 'recharts';
import apiClient from '@/lib/api';

const COLORS = ['#166534', '#22c55e', '#84cc16', '#eab308'];

export default function SuperAdminDashboard() {
  const [stats, setStats] = useState(null);
  const [revenue, setRevenue] = useState(null);
  const [subscriptions, setSubscriptions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, revRes, subRes] = await Promise.allSettled([
        apiClient.get('/super-admin/stats'),
        apiClient.get('/super-admin/revenue'),
        apiClient.get('/super-admin/subscriptions')
      ]);

      if (statsRes.status === 'fulfilled') setStats(statsRes.value.data);
      if (revRes.status === 'fulfilled') setRevenue(revRes.value.data);
      if (subRes.status === 'fulfilled') setSubscriptions(subRes.value.data.subscriptions || []);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="flex items-center justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-primary" /></div>;
  }

  const statCards = [
    { title: 'Total Tenants', value: stats?.total_tenants || 0, icon: Building2, color: 'text-blue-600', bg: 'bg-blue-50' },
    { title: 'Active Subscriptions', value: stats?.active_subscriptions || 0, icon: CreditCard, color: 'text-green-600', bg: 'bg-green-50' },
    { title: 'Revenue This Month', value: `₹${(stats?.revenue_this_month || 0).toLocaleString('en-IN')}`, icon: TrendingUp, color: 'text-purple-600', bg: 'bg-purple-50' },
    { title: 'New Signups (7 days)', value: stats?.new_signups_this_week || 0, icon: Users, color: 'text-orange-600', bg: 'bg-orange-50' }
  ];

  // Prepare chart data
  const monthlyRevenue = (revenue?.monthly_breakdown || []).map(m => ({
    month: m._id,
    revenue: m.revenue,
    count: m.count
  }));

  // Subscription status breakdown
  const statusCounts = subscriptions.reduce((acc, s) => {
    acc[s.status] = (acc[s.status] || 0) + 1;
    return acc;
  }, {});
  const statusData = Object.entries(statusCounts).map(([name, value]) => ({ name, value }));

  return (
    <div className="space-y-8" data-testid="super-admin-dashboard">
      <div>
        <h1 className="text-4xl font-bold mb-2">Platform Overview</h1>
        <p className="text-muted-foreground">Monitor your entire Shritech Digital platform</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {statCards.map((stat, idx) => (
          <Card key={idx} data-testid={`stat-card-${idx}`}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{stat.title}</CardTitle>
              <div className={`p-2 rounded-lg ${stat.bg}`}>
                <stat.icon className={`h-5 w-5 ${stat.color}`} />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold">{stat.value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-2 gap-6">
        {/* Monthly Revenue Trend */}
        <Card>
          <CardHeader>
            <CardTitle>Monthly Revenue Trend</CardTitle>
            <CardDescription>Revenue over the last 6 months</CardDescription>
          </CardHeader>
          <CardContent>
            {monthlyRevenue.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={monthlyRevenue}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" stroke="#64748b" />
                  <YAxis stroke="#64748b" />
                  <Tooltip 
                    formatter={(value) => [`₹${value}`, 'Revenue']}
                    contentStyle={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: '8px' }}
                  />
                  <Line type="monotone" dataKey="revenue" stroke="#166534" strokeWidth={2} dot={{ fill: '#166534', r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-center text-muted-foreground py-12">No revenue data yet</p>
            )}
          </CardContent>
        </Card>

        {/* Subscription Status */}
        <Card>
          <CardHeader>
            <CardTitle>Subscription Status</CardTitle>
            <CardDescription>Current subscription distribution</CardDescription>
          </CardHeader>
          <CardContent>
            {statusData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={statusData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                    outerRadius={100}
                    fill="#8884d8"
                    dataKey="value"
                  >
                    {statusData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-center text-muted-foreground py-12">No subscription data yet</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Payment Count Bar Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Payment Count (Monthly)</CardTitle>
          <CardDescription>Number of successful payments per month</CardDescription>
        </CardHeader>
        <CardContent>
          {monthlyRevenue.length > 0 ? (
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={monthlyRevenue}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" stroke="#64748b" />
                <YAxis stroke="#64748b" />
                <Tooltip contentStyle={{ background: '#fff', border: '1px solid #e2e8f0', borderRadius: '8px' }} />
                <Bar dataKey="count" fill="#22c55e" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-center text-muted-foreground py-12">No payment data yet</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
