import React, { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Progress } from '@/components/ui/progress';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { toast } from 'sonner';
import { CreditCard, Check, AlertTriangle, Loader2 } from 'lucide-react';
import apiClient from '@/lib/api';

export default function SubscriptionPage() {
  const { userDetails } = useAuth();
  const [subscription, setSubscription] = useState(null);
  const [history, setHistory] = useState([]);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showPlans, setShowPlans] = useState(false);
  const [paymentLoading, setPaymentLoading] = useState(false);

  useEffect(() => {
    if (userDetails?.tenant_id) {
      fetchData();
    }
  }, [userDetails]);

  const fetchData = async () => {
    try {
      const [subRes, histRes, plansRes] = await Promise.allSettled([
        apiClient.get(`/subscriptions/current/${userDetails.tenant_id}`),
        apiClient.get(`/subscriptions/history/${userDetails.tenant_id}`),
        apiClient.get(`/subscriptions/plans`)
      ]);

      if (subRes.status === 'fulfilled') setSubscription(subRes.value.data);
      if (histRes.status === 'fulfilled') setHistory(histRes.value.data.payments || []);
      if (plansRes.status === 'fulfilled') setPlans(plansRes.value.data.plans || []);
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadRazorpay = () => new Promise((resolve) => {
    if (window.Razorpay) return resolve(true);
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });

  const handleRenewOrUpgrade = async (plan) => {
    setPaymentLoading(true);
    try {
      const loaded = await loadRazorpay();
      if (!loaded) {
        toast.error('Failed to load payment gateway');
        return;
      }

      const orderRes = await apiClient.post('/payments/create-order', {
        tenant_id: userDetails.tenant_id,
        amount: plan.price,
        payment_type: 'subscription'
      });

      const { order_id, amount, currency, key_id } = orderRes.data;

      const options = {
        key: key_id,
        amount,
        currency,
        name: 'Shritech Digital',
        description: `${plan.name} Plan - Monthly Subscription`,
        order_id,
        prefill: {
          name: userDetails.name,
          email: userDetails.email
        },
        theme: { color: '#166534' },
        handler: async (response) => {
          try {
            await apiClient.post('/payments/verify', null, {
              params: {
                order_id: response.razorpay_order_id,
                payment_id: response.razorpay_payment_id,
                signature: response.razorpay_signature
              }
            });

            await apiClient.post('/subscriptions/create', null, {
              params: {
                tenant_id: userDetails.tenant_id,
                plan_id: plan.plan_id,
                payment_id: response.razorpay_payment_id
              }
            });

            toast.success('Subscription activated successfully!');
            setShowPlans(false);
            fetchData();
          } catch (e) {
            toast.error('Payment verification failed');
          }
        },
        modal: { ondismiss: () => setPaymentLoading(false) }
      };

      new window.Razorpay(options).open();
    } catch (error) {
      console.error(error);
      toast.error('Failed to initiate payment');
    } finally {
      setPaymentLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  const statusColors = {
    active: 'bg-green-100 text-green-700 border-green-200',
    grace: 'bg-yellow-100 text-yellow-700 border-yellow-200',
    expired: 'bg-red-100 text-red-700 border-red-200',
    locked: 'bg-gray-100 text-gray-700 border-gray-200'
  };

  return (
    <div className="space-y-8" data-testid="subscription-page">
      <div className="flex justify-between items-start flex-wrap gap-4">
        <div>
          <h1 className="text-4xl font-bold mb-2">Subscription</h1>
          <p className="text-muted-foreground">Manage your plan and billing</p>
        </div>
        <Button
          onClick={() => setShowPlans(true)}
          data-testid="btn-change-plan"
        >
          <CreditCard className="h-4 w-4 mr-2" />
          {subscription ? 'Renew / Upgrade' : 'Choose Plan'}
        </Button>
      </div>

      {/* Current Subscription */}
      {subscription ? (
        <Card>
          <CardHeader>
            <CardTitle>Current Plan</CardTitle>
            <CardDescription>Your active subscription details</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid md:grid-cols-3 gap-6">
              <div>
                <p className="text-sm text-muted-foreground mb-1">Plan</p>
                <p className="text-2xl font-bold">{subscription.plan_name}</p>
                <p className="text-sm text-muted-foreground mt-1">₹{subscription.amount}/month</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Status</p>
                <Badge className={statusColors[subscription.status]}>
                  {subscription.status.toUpperCase()}
                </Badge>
                {subscription.status === 'grace' && (
                  <p className="text-xs text-yellow-700 mt-2 flex items-center">
                    <AlertTriangle className="h-3 w-3 mr-1" />
                    Renew to avoid service interruption
                  </p>
                )}
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Days Remaining</p>
                <p className="text-2xl font-bold">{subscription.days_remaining}</p>
                <Progress
                  value={Math.min(100, (subscription.days_remaining / 30) * 100)}
                  className="mt-2"
                />
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-6 pt-6 border-t">
              <div>
                <p className="text-sm text-muted-foreground mb-1">Started On</p>
                <p className="font-medium">{new Date(subscription.start_date).toLocaleDateString('en-IN')}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground mb-1">Expires On</p>
                <p className="font-medium">{new Date(subscription.end_date).toLocaleDateString('en-IN')}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-muted-foreground mb-4">No active subscription</p>
            <Button onClick={() => setShowPlans(true)}>Choose a Plan</Button>
          </CardContent>
        </Card>
      )}

      {/* Payment History */}
      <Card>
        <CardHeader>
          <CardTitle>Payment History</CardTitle>
          <CardDescription>Your past subscription payments</CardDescription>
        </CardHeader>
        <CardContent>
          {history.length === 0 ? (
            <p className="text-center text-muted-foreground py-8">No payment history yet</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Transaction ID</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {history.map((payment) => (
                  <TableRow key={payment.payment_id} data-testid="payment-row">
                    <TableCell>{new Date(payment.created_at).toLocaleDateString('en-IN')}</TableCell>
                    <TableCell className="font-medium">₹{payment.amount}</TableCell>
                    <TableCell>
                      <Badge variant={payment.status === 'success' ? 'default' : 'secondary'}>
                        {payment.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-xs font-mono">{payment.razorpay_payment_id || '-'}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Plan Selection Dialog */}
      <Dialog open={showPlans} onOpenChange={setShowPlans}>
        <DialogContent className="max-w-4xl">
          <DialogHeader>
            <DialogTitle>Choose Your Plan</DialogTitle>
            <DialogDescription>Select a plan that fits your dairy business</DialogDescription>
          </DialogHeader>
          <div className="grid md:grid-cols-3 gap-4 mt-4">
            {plans.map((plan) => (
              <div
                key={plan.plan_id}
                className={`border rounded-lg p-6 ${
                  subscription?.plan_id === plan.plan_id ? 'border-primary bg-accent' : 'border-border'
                }`}
                data-testid={`plan-${plan.plan_id}`}
              >
                <h3 className="text-xl font-bold mb-2">{plan.name}</h3>
                <div className="text-3xl font-bold mb-4">₹{plan.price}<span className="text-sm font-normal text-muted-foreground">/month</span></div>
                <ul className="space-y-2 mb-6 text-sm">
                  {plan.features.map((f, i) => (
                    <li key={i} className="flex items-start">
                      <Check className="h-4 w-4 text-primary mr-2 mt-0.5 flex-shrink-0" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
                <Button
                  className="w-full"
                  variant={subscription?.plan_id === plan.plan_id ? 'outline' : 'default'}
                  onClick={() => handleRenewOrUpgrade(plan)}
                  disabled={paymentLoading}
                  data-testid={`btn-select-${plan.plan_id}`}
                >
                  {subscription?.plan_id === plan.plan_id ? 'Renew' : 'Select'}
                </Button>
              </div>
            ))}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
