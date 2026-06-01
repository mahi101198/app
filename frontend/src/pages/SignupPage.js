import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { toast } from 'sonner';

export default function SignupPage() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    ownerName: '',
    email: '',
    password: '',
    confirmPassword: '',
    mobile: '',
    dairyName: '',
    address: '',
    city: '',
    state: '',
    pinCode: ''
  });
  const [loading, setLoading] = useState(false);

  const indianStates = [
    'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh',
    'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka',
    'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram',
    'Nagaland', 'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu',
    'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal'
  ];

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    // Validation
    if (formData.password !== formData.confirmPassword) {
      toast.error('Passwords do not match');
      return;
    }

    if (formData.password.length < 6) {
      toast.error('Password must be at least 6 characters');
      return;
    }

    if (!/^[6-9]\d{9}$/.test(formData.mobile)) {
      toast.error('Please enter a valid 10-digit mobile number');
      return;
    }

    if (!/^\d{6}$/.test(formData.pinCode)) {
      toast.error('Please enter a valid 6-digit PIN code');
      return;
    }

    setLoading(true);
    
    // Store form data and redirect to payment
    sessionStorage.setItem('signupData', JSON.stringify(formData));
    toast.success('Registration details saved. Proceeding to payment...');
    
    setTimeout(() => {
      navigate('/payment/setup');
    }, 1000);
  };

  return (
    <div className="min-h-screen bg-background flex">
      {/* Left side - Form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-md">
          <div className="mb-8">
            <Link to="/" className="flex items-center space-x-3 mb-6">
              <img 
                src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/898f70e2796cc36408c623cf28bf79c8ae6dd1a3d570da80d01967966caedbdc.png" 
                alt="Shritech Digital"
                className="h-10 w-10"
              />
              <span className="text-xl font-bold">Shritech Digital</span>
            </Link>
            <h1 className="text-4xl sm:text-5xl font-bold mb-2">Get Started</h1>
            <p className="text-base text-muted-foreground">Create your dairy account in minutes</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Owner Details */}
            <div className="space-y-4">
              <h3 className="text-lg font-semibold">Owner Information</h3>
              
              <div>
                <Label htmlFor="ownerName">Owner Name</Label>
                <Input
                  id="ownerName"
                  name="ownerName"
                  type="text"
                  required
                  value={formData.ownerName}
                  onChange={handleChange}
                  data-testid="input-owner-name"
                  placeholder="Enter your full name"
                />
              </div>

              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  name="email"
                  type="email"
                  required
                  value={formData.email}
                  onChange={handleChange}
                  data-testid="input-email"
                  placeholder="your@email.com"
                />
              </div>

              <div>
                <Label htmlFor="mobile">Mobile Number</Label>
                <div className="flex">
                  <span className="inline-flex items-center px-3 rounded-l-md border border-r-0 border-input bg-muted text-sm">
                    +91
                  </span>
                  <Input
                    id="mobile"
                    name="mobile"
                    type="tel"
                    required
                    value={formData.mobile}
                    onChange={handleChange}
                    data-testid="input-mobile"
                    placeholder="9876543210"
                    className="rounded-l-none"
                    maxLength="10"
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  name="password"
                  type="password"
                  required
                  value={formData.password}
                  onChange={handleChange}
                  data-testid="input-password"
                  placeholder="Min. 6 characters"
                />
              </div>

              <div>
                <Label htmlFor="confirmPassword">Confirm Password</Label>
                <Input
                  id="confirmPassword"
                  name="confirmPassword"
                  type="password"
                  required
                  value={formData.confirmPassword}
                  onChange={handleChange}
                  data-testid="input-confirm-password"
                  placeholder="Repeat your password"
                />
              </div>
            </div>

            {/* Dairy Details */}
            <div className="space-y-4 pt-4 border-t">
              <h3 className="text-lg font-semibold">Dairy Information</h3>
              
              <div>
                <Label htmlFor="dairyName">Dairy Name</Label>
                <Input
                  id="dairyName"
                  name="dairyName"
                  type="text"
                  required
                  value={formData.dairyName}
                  onChange={handleChange}
                  data-testid="input-dairy-name"
                  placeholder="Your Dairy Name"
                />
              </div>

              <div>
                <Label htmlFor="address">Dairy Address</Label>
                <Input
                  id="address"
                  name="address"
                  type="text"
                  required
                  value={formData.address}
                  onChange={handleChange}
                  data-testid="input-address"
                  placeholder="Street address"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="city">City/Village</Label>
                  <Input
                    id="city"
                    name="city"
                    type="text"
                    required
                    value={formData.city}
                    onChange={handleChange}
                    data-testid="input-city"
                    placeholder="City"
                  />
                </div>

                <div>
                  <Label htmlFor="pinCode">PIN Code</Label>
                  <Input
                    id="pinCode"
                    name="pinCode"
                    type="text"
                    required
                    value={formData.pinCode}
                    onChange={handleChange}
                    data-testid="input-pincode"
                    placeholder="123456"
                    maxLength="6"
                  />
                </div>
              </div>

              <div>
                <Label htmlFor="state">State</Label>
                <Select
                  value={formData.state}
                  onValueChange={(value) => setFormData({ ...formData, state: value })}
                >
                  <SelectTrigger data-testid="select-state">
                    <SelectValue placeholder="Select state" />
                  </SelectTrigger>
                  <SelectContent>
                    {indianStates.map((state) => (
                      <SelectItem key={state} value={state}>
                        {state}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <Button
              type="submit"
              className="w-full"
              disabled={loading}
              data-testid="btn-proceed-payment"
            >
              {loading ? 'Processing...' : 'Proceed to Payment (₹1000)'}
            </Button>

            <p className="text-center text-sm text-muted-foreground">
              Already have an account?{' '}
              <Link to="/login" className="text-primary hover:underline" data-testid="link-login">
                Login here
              </Link>
            </p>
          </form>
        </div>
      </div>

      {/* Right side - Image */}
      <div className="hidden lg:block flex-1 bg-muted relative">
        <img
          src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/3b402373ce0c867691eb9afacbe746269b8a8a56b1301d54485d12601f54c1b6.png"
          alt="Dairy Management"
          className="absolute inset-0 w-full h-full object-cover"
        />
      </div>
    </div>
  );
}
