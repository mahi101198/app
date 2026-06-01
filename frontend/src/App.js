import React from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "@/contexts/AuthContext";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { Toaster } from "@/components/ui/sonner";

// Public Pages
import LandingPage from "@/pages/LandingPage";
import SignupPage from "@/pages/SignupPage";
import LoginPage from "@/pages/LoginPage";
import ForgotPasswordPage from "@/pages/ForgotPasswordPage";
import PaymentSetupPage from "@/pages/PaymentSetupPage";
import PaymentSuccessPage from "@/pages/PaymentSuccessPage";

// Dashboard Layout & Pages
import DashboardLayout from "@/layouts/DashboardLayout";
import DashboardHome from "@/pages/dashboard/DashboardHome";
import CollectorsPage from "@/pages/dashboard/CollectorsPage";
import SubscriptionPage from "@/pages/dashboard/SubscriptionPage";
import ProfilePage from "@/pages/dashboard/ProfilePage";
import SupportPage from "@/pages/dashboard/SupportPage";

// Super Admin
import SuperAdminLayout from "@/layouts/SuperAdminLayout";
import SuperAdminDashboard from "@/pages/SuperAdminDashboard";
import TenantsListPage from "@/pages/super-admin/TenantsListPage";
import TenantDetailPage from "@/pages/super-admin/TenantDetailPage";
import SubscriptionsListPage from "@/pages/super-admin/SubscriptionsListPage";
import RevenuePage from "@/pages/super-admin/RevenuePage";
import PlansPage from "@/pages/super-admin/PlansPage";
import SettingsPage from "@/pages/super-admin/SettingsPage";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public Routes */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/payment/setup" element={<PaymentSetupPage />} />
          <Route path="/payment/success" element={<PaymentSuccessPage />} />

          {/* Protected Dairy Admin Routes */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardHome />} />
            <Route path="collectors" element={<CollectorsPage />} />
            <Route path="subscription" element={<SubscriptionPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="support" element={<SupportPage />} />
          </Route>

          {/* Protected Super Admin Routes */}
          <Route
            path="/super-admin"
            element={
              <ProtectedRoute requireSuperAdmin>
                <SuperAdminLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<SuperAdminDashboard />} />
            <Route path="tenants" element={<TenantsListPage />} />
            <Route path="tenants/:tenantId" element={<TenantDetailPage />} />
            <Route path="subscriptions" element={<SubscriptionsListPage />} />
            <Route path="revenue" element={<RevenuePage />} />
            <Route path="plans" element={<PlansPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
        </Routes>
        <Toaster />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
