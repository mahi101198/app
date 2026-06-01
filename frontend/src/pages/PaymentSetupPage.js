import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { toast } from 'sonner';
import axios from 'axios';
import { getFirebaseAuth } from '@/lib/firebase';
import { createUserWithEmailAndPassword } from 'firebase/auth';
import { Loader2, CheckCircle } from 'lucide-react';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function PaymentSetupPage() {
  const navigate = useNavigate();
  const [signupData, setSignupData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    // Get signup data from session
    const data = sessionStorage.getItem('signupData');
    if (!data) {
      toast.error('No registration data found. Please signup again.');
      navigate('/signup');
      return;
    }
    setSignupData(JSON.parse(data));
  }, [navigate]);

  const loadRazorpayScript = () => {
    return new Promise((resolve) => {
      const script = document.createElement('script');
      script.src = 'https://checkout.razorpay.com/v1/checkout.js';
      script.onload = () => resolve(true);
      script.onerror = () => resolve(false);
      document.body.appendChild(script);
    });
  };

  const handlePayment = async () => {
    if (!signupData) return;

    setLoading(true);

    try {
      // Load Razorpay script
      const scriptLoaded = await loadRazorpayScript();
      if (!scriptLoaded) {
        toast.error('Failed to load payment gateway');
        return;
      }

      // Create temporary tenant ID for payment
      const tempTenantId = `temp_${Date.now()}`;

      // Create payment order
      const orderResponse = await axios.post(`${API}/payments/create-order`, {
        tenant_id: tempTenantId,
        amount: 1000,
        payment_type: 'setup'
      });

      const { order_id, amount, currency, key_id } = orderResponse.data;

      // Razorpay options
      const options = {
        key: key_id,
        amount: amount,
        currency: currency,
        name: 'Shritech Digital',
        description: 'One-time Setup Fee',
        order_id: order_id,
        prefill: {
          name: signupData.ownerName,
          email: signupData.email,
          contact: `+91${signupData.mobile}`
        },
        theme: {
          color: '#166534'
        },
        handler: async function (response) {
          await handlePaymentSuccess(response, tempTenantId);
        },
        modal: {
          ondismiss: function() {
            toast.error('Payment cancelled');
            setLoading(false);
          }
        }
      };

      const razorpay = new window.Razorpay(options);
      razorpay.open();
    } catch (error) {
      console.error('Payment error:', error);
      toast.error('Failed to initiate payment');
      setLoading(false);
    }
  };

  const handlePaymentSuccess = async (razorpayResponse, tempTenantId) => {
    setProcessing(true);

    try {
      // Verify payment
      await axios.post(`${API}/payments/verify`, {
        order_id: razorpayResponse.razorpay_order_id,
        payment_id: razorpayResponse.razorpay_payment_id,
        signature: razorpayResponse.razorpay_signature
      });

      // Create Firebase user
      const auth = getFirebaseAuth();
      const userCredential = await createUserWithEmailAndPassword(
        auth,
        signupData.email,
        signupData.password
      );

      const uid = userCredential.user.uid;

      // Register dairy owner in backend
      const registrationData = {
        user_data: {
          email: signupData.email,
          password: signupData.password,
          name: signupData.ownerName,
          mobile: signupData.mobile
        },
        tenant_data: {
          dairy_name: signupData.dairyName,
          owner_name: signupData.ownerName,
          email: signupData.email,
          mobile: signupData.mobile,
          address: signupData.address,
          city: signupData.city,
          state: signupData.state,
          pin_code: signupData.pinCode
        }
      };

      await axios.post(`${API}/auth/register`, registrationData);

      // Create initial subscription (first month free)
      await axios.post(`${API}/subscriptions/create`, {
        tenant_id: uid,
        plan_id: 'plan_basic',
        payment_id: razorpayResponse.razorpay_payment_id
      });

      // Clear session data
      sessionStorage.removeItem('signupData');

      toast.success('Registration successful! Welcome to Shritech Digital');
      
      // Redirect to success page
      navigate('/payment/success');
    } catch (error) {
      console.error('Registration error:', error);
      toast.error('Payment successful but registration failed. Please contact support.');
    } finally {
      setProcessing(false);
    }
  };

  if (!signupData) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-8">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <img 
            src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/898f70e2796cc36408c623cf28bf79c8ae6dd1a3d570da80d01967966caedbdc.png" 
            alt="Shritech Digital"
            className="h-16 w-16 mx-auto mb-4"
          />
          <h1 className="text-4xl font-bold mb-2">Complete Your Setup</h1>
          <p className="text-muted-foreground">One-time setup fee to activate your account</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Payment Details</CardTitle>
            <CardDescription>Pay once, use forever with monthly subscription</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="bg-muted p-6 rounded-lg">
              <div className="flex justify-between items-center mb-4">
                <span className="font-semibold">One-time Setup Fee</span>
                <span className="text-2xl font-bold">₹1,000</span>
              </div>
              <div className="space-y-2 text-sm text-muted-foreground">
                <div className="flex items-start space-x-2">
                  <CheckCircle className="h-5 w-5 text-primary flex-shrink-0" />
                  <span>Complete dairy management system</span>
                </div>
                <div className="flex items-start space-x-2">
                  <CheckCircle className="h-5 w-5 text-primary flex-shrink-0" />
                  <span>Mobile app for collectors</span>
                </div>
                <div className="flex items-start space-x-2">
                  <CheckCircle className="h-5 w-5 text-primary flex-shrink-0" />
                  <span>Free setup support and training</span>
                </div>
                <div className="flex items-start space-x-2">
                  <CheckCircle className="h-5 w-5 text-primary flex-shrink-0" />
                  <span>First month subscription included</span>
                </div>
              </div>
            </div>

            <div className="border-t pt-6">
              <h3 className="font-semibold mb-4">Your Details</h3>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-muted-foreground">Owner Name</p>
                  <p className="font-medium">{signupData.ownerName}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Email</p>
                  <p className="font-medium">{signupData.email}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Dairy Name</p>
                  <p className="font-medium">{signupData.dairyName}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Mobile</p>
                  <p className="font-medium">+91 {signupData.mobile}</p>
                </div>
              </div>
            </div>

            {processing ? (
              <div className="text-center py-8">
                <Loader2 className="h-12 w-12 animate-spin text-primary mx-auto mb-4" />
                <p className="text-lg font-semibold">Setting up your account...</p>
                <p className="text-sm text-muted-foreground">Please wait while we complete your registration</p>
              </div>
            ) : (
              <div className="space-y-4">
                <Button
                  onClick={handlePayment}
                  disabled={loading}
                  className="w-full"
                  size="lg"
                  data-testid="btn-pay-now"
                >
                  {loading ? 'Loading...' : 'Pay ₹1,000 & Complete Setup'}
                </Button>
                <p className="text-xs text-center text-muted-foreground">
                  Secure payment powered by Razorpay. Your payment information is safe and encrypted.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
