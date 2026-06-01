import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { toast } from 'sonner';
import { ArrowLeft, Building2, User, Mail, Phone, MapPin, Loader2, Power, PowerOff } from 'lucide-react';
import apiClient from '@/lib/api';

export default function TenantDetailPage() {
  const { tenantId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDetails();
  }, [tenantId]);

  const fetchDetails = async () => {
    try {
      const response = await apiClient.get(`/super-admin/tenants/${tenantId}`);
      setData(response.data);
    } catch (error) {
      console.error('Error:', error);
      toast.error('Failed to load tenant details');
    } finally {
      setLoading(false);
    }
  };

  const handleStatusChange = async (newStatus) => {
    try {
      await apiClient.put(`/super-admin/tenants/${tenantId}/status`, null, {
        params: { status: newStatus }
      });
      toast.success(`Tenant ${newStatus === 'active' ? 'activated' : 'suspended'} successfully`);
      fetchDetails();
    } catch (error) {
      toast.error('Failed to update status');
    }
  };

  if (loading) {
    return <div className="flex justify-center py-20"><Loader2 className="h-8 w-8 animate-spin text-primary" /></div>;
  }

  if (!data?.tenant) {
    return <p className="text-center py-12">Tenant not found</p>;
  }

  const { tenant, subscription, collectors_count, payment_history } = data;

  return (
    <div className="space-y-8" data-testid="tenant-detail-page">
      <Button variant="ghost" onClick={() => navigate('/super-admin/tenants')} data-testid="btn-back">
        <ArrowLeft className="h-4 w-4 mr-2" />
        Back to Tenants
      </Button>

      <div className="flex justify-between items-start flex-wrap gap-4">
        <div>
          <h1 className="text-4xl font-bold mb-2">{tenant.dairy_name}</h1>
          <Badge variant={tenant.status === 'active' ? 'default' : 'secondary'}>
            {tenant.status?.toUpperCase()}
          </Badge>
        </div>
        <div className="flex gap-2">
          {tenant.status === 'active' ? (
            <Button variant="destructive" onClick={() => handleStatusChange('suspended')} data-testid="btn-suspend">
              <PowerOff className="h-4 w-4 mr-2" />
              Suspend
            </Button>
          ) : (
            <Button onClick={() => handleStatusChange('active')} data-testid="btn-activate">
              <Power className="h-4 w-4 mr-2" />
              Activate
            </Button>
          )}
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center"><Building2 className="h-5 w-5 mr-2" /> Dairy Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div><p className="text-muted-foreground">Tenant ID</p><p className="font-mono text-xs break-all">{tenant.tenant_id}</p></div>
            <div className="flex items-start">
              <MapPin className="h-4 w-4 mr-2 mt-0.5 text-muted-foreground" />
              <div><p>{tenant.address}</p><p>{tenant.city}, {tenant.state} {tenant.pin_code}</p></div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center"><User className="h-5 w-5 mr-2" /> Owner</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div><p className="text-muted-foreground">Name</p><p className="font-medium">{tenant.owner_name}</p></div>
            <div className="flex items-center"><Mail className="h-4 w-4 mr-2 text-muted-foreground" />{tenant.email}</div>
            <div className="flex items-center"><Phone className="h-4 w-4 mr-2 text-muted-foreground" />+91 {tenant.mobile}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Quick Stats</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div><p className="text-muted-foreground">Collectors</p><p className="text-2xl font-bold">{collectors_count}</p></div>
            <div><p className="text-muted-foreground">Created</p><p className="font-medium">{new Date(tenant.created_at).toLocaleDateString('en-IN')}</p></div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Current Subscription</CardTitle>
        </CardHeader>
        <CardContent>
          {subscription ? (
            <div className="grid md:grid-cols-4 gap-4 text-sm">
              <div><p className="text-muted-foreground">Plan</p><p className="font-semibold">{subscription.plan_name}</p></div>
              <div><p className="text-muted-foreground">Amount</p><p className="font-semibold">₹{subscription.amount}/mo</p></div>
              <div><p className="text-muted-foreground">Status</p><Badge>{subscription.status}</Badge></div>
              <div><p className="text-muted-foreground">Expires</p><p className="font-semibold">{new Date(subscription.end_date).toLocaleDateString('en-IN')}</p></div>
            </div>
          ) : (
            <p className="text-muted-foreground">No active subscription</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Payment History</CardTitle>
          <CardDescription>Recent successful payments</CardDescription>
        </CardHeader>
        <CardContent>
          {payment_history?.length > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Payment ID</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {payment_history.map((p) => (
                  <TableRow key={p.payment_id}>
                    <TableCell>{new Date(p.created_at).toLocaleDateString('en-IN')}</TableCell>
                    <TableCell className="font-medium">₹{p.amount}</TableCell>
                    <TableCell><Badge variant="outline">{p.payment_type}</Badge></TableCell>
                    <TableCell className="font-mono text-xs">{p.razorpay_payment_id || '-'}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : (
            <p className="text-center text-muted-foreground py-8">No payment history</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
