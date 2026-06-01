import React, { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Users, Package, TrendingUp, Clock } from 'lucide-react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function DashboardHome() {
  const { userDetails } = useAuth();
  const [stats, setStats] = useState(null);
  const [subscription, setSubscription] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      if (!userDetails?.tenant_id) return;

      // Fetch tenant stats
      const statsRes = await axios.get(`${API}/tenants/stats/${userDetails.tenant_id}`);
      setStats(statsRes.data);

      // Fetch subscription
      const subRes = await axios.get(`${API}/subscriptions/current/${userDetails.tenant_id}`);
      setSubscription(subRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    {
      title: 'Total Collectors',
      value: stats?.collectors_count || 0,
      icon: Users,
      color: 'text-blue-600',
      bg: 'bg-blue-50'
    },
    {
      title: 'Total Customers',
      value: stats?.customers_count || 0,
      icon: Package,
      color: 'text-green-600',
      bg: 'bg-green-50'
    },
    {
      title: 'Total Collections',
      value: stats?.collections_count || 0,
      icon: TrendingUp,
      color: 'text-purple-600',
      bg: 'bg-purple-50'
    }
  ];

  return (
    <div className="space-y-8" data-testid="dashboard-home">
      <div>
        <h1 className="text-4xl font-bold mb-2">Welcome, {userDetails?.name}!</h1>
        <p className="text-muted-foreground">
          Here's what's happening with your dairy business today.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {statCards.map((stat, index) => (
          <Card key={index} data-testid={`stat-card-${index}`}>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {stat.title}
              </CardTitle>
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

      {/* Subscription Status */}
      {subscription && (
        <Card>
          <CardHeader>
            <CardTitle>Current Subscription</CardTitle>
            <CardDescription>Your active plan and billing information</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-3 gap-6">
              <div>
                <p className="text-sm text-muted-foreground mb-1">Plan</p>
                <p className="text-lg font-semibold">{subscription.plan_name}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Status</p>
                <span className={`inline-block px-3 py-1 rounded-full text-sm font-medium ${
                  subscription.status === 'active' 
                    ? 'bg-green-100 text-green-700' 
                    : subscription.status === 'grace'
                    ? 'bg-yellow-100 text-yellow-700'
                    : 'bg-red-100 text-red-700'
                }`}>
                  {subscription.status.toUpperCase()}
                </span>
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Days Remaining</p>
                <div className="flex items-center space-x-2">
                  <Clock className="h-5 w-5 text-muted-foreground" />
                  <p className="text-lg font-semibold">{subscription.days_remaining} days</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
          <CardDescription>Common tasks to manage your dairy</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <button 
              onClick={() => window.location.href = '/dashboard/collectors'}
              className="p-4 border border-border rounded-lg hover:bg-muted transition-colors text-left"
              data-testid="quick-action-collectors"
            >
              <Users className="h-6 w-6 text-primary mb-2" />
              <p className="font-semibold mb-1">Manage Collectors</p>
              <p className="text-sm text-muted-foreground">Add or edit collector accounts</p>
            </button>
            <button 
              onClick={() => window.location.href = '/dashboard/profile'}
              className="p-4 border border-border rounded-lg hover:bg-muted transition-colors text-left"
              data-testid="quick-action-profile"
            >
              <Package className="h-6 w-6 text-primary mb-2" />
              <p className="font-semibold mb-1">Update Profile</p>
              <p className="text-sm text-muted-foreground">Edit dairy information</p>
            </button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
