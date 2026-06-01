import React, { useState } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { 
  LayoutDashboard, 
  Building2, 
  CreditCard, 
  TrendingUp,
  Package,
  Settings,
  LogOut,
  Menu,
  X
} from 'lucide-react';

export default function SuperAdminLayout() {
  const { userDetails, signOut } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  const navItems = [
    { path: '/super-admin', icon: LayoutDashboard, label: 'Dashboard', exact: true },
    { path: '/super-admin/tenants', icon: Building2, label: 'Tenants' },
    { path: '/super-admin/subscriptions', icon: CreditCard, label: 'Subscriptions' },
    { path: '/super-admin/revenue', icon: TrendingUp, label: 'Revenue' },
    { path: '/super-admin/plans', icon: Package, label: 'Plans' },
    { path: '/super-admin/settings', icon: Settings, label: 'Settings' }
  ];

  return (
    <div className="min-h-screen bg-background">
      <nav className="backdrop-blur-xl bg-white/70 border-b border-white/40 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-4">
              <button
                onClick={() => setSidebarOpen(!sidebarOpen)}
                className="lg:hidden"
                data-testid="btn-toggle-sidebar"
              >
                {sidebarOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
              </button>
              <div className="flex items-center space-x-3">
                <img 
                  src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/898f70e2796cc36408c623cf28bf79c8ae6dd1a3d570da80d01967966caedbdc.png" 
                  alt="Shritech Digital"
                  className="h-8 w-8"
                />
                <div className="hidden sm:block">
                  <span className="text-lg font-bold">Shritech Digital</span>
                  <span className="ml-2 px-2 py-0.5 text-xs bg-primary text-primary-foreground rounded">ADMIN</span>
                </div>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <div className="text-right hidden sm:block">
                <p className="text-sm font-medium">{userDetails?.name}</p>
                <p className="text-xs text-muted-foreground">Super Admin</p>
              </div>
              <Button variant="outline" size="sm" onClick={handleSignOut} data-testid="btn-logout">
                <LogOut className="h-4 w-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </nav>

      <div className="flex">
        <aside 
          className={`
            fixed lg:static inset-y-0 left-0 z-40 w-64 bg-card border-r border-border transform transition-transform duration-300 lg:transform-none
            ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
            mt-16 lg:mt-0
          `}
        >
          <nav className="p-4 space-y-2">
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.exact}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors ${
                    isActive
                      ? 'bg-primary text-primary-foreground'
                      : 'hover:bg-muted text-muted-foreground hover:text-foreground'
                  }`
                }
                data-testid={`nav-${item.label.toLowerCase()}`}
              >
                <item.icon className="h-5 w-5" />
                <span className="font-medium">{item.label}</span>
              </NavLink>
            ))}
          </nav>
        </aside>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>

      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/50 z-30 lg:hidden" onClick={() => setSidebarOpen(false)} />
      )}
    </div>
  );
}
