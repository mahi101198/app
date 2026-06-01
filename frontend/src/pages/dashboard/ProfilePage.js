import React, { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { toast } from 'sonner';
import { Loader2, Upload, Save } from 'lucide-react';
import apiClient from '@/lib/api';

export default function ProfilePage() {
  const { userDetails } = useAuth();
  const [tenant, setTenant] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState({
    dairy_name: '',
    tagline: '',
    address: '',
    city: '',
    state: '',
    pin_code: '',
    mobile: '',
    email: '',
    logo_url: ''
  });

  useEffect(() => {
    if (userDetails?.tenant_id) {
      fetchProfile();
    }
  }, [userDetails]);

  const fetchProfile = async () => {
    try {
      const response = await apiClient.get(`/tenants/profile/${userDetails.tenant_id}`);
      setTenant(response.data);
      setFormData({
        dairy_name: response.data.dairy_name || '',
        tagline: response.data.tagline || '',
        address: response.data.address || '',
        city: response.data.city || '',
        state: response.data.state || '',
        pin_code: response.data.pin_code || '',
        mobile: response.data.mobile || '',
        email: response.data.email || '',
        logo_url: response.data.logo_url || ''
      });
    } catch (error) {
      console.error('Error:', error);
      toast.error('Failed to load profile');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiClient.put(`/tenants/profile/${userDetails.tenant_id}`, formData);
      toast.success('Profile updated successfully!');
      fetchProfile();
    } catch (error) {
      console.error('Error:', error);
      toast.error('Failed to update profile');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="profile-page">
      <div>
        <h1 className="text-4xl font-bold mb-2">Dairy Profile</h1>
        <p className="text-muted-foreground">Manage your dairy business information</p>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* Logo Section */}
        <Card>
          <CardHeader>
            <CardTitle>Logo & Branding</CardTitle>
            <CardDescription>Add your dairy logo (paste image URL)</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center space-x-6">
              <div className="w-24 h-24 rounded-lg border-2 border-dashed border-border flex items-center justify-center bg-muted overflow-hidden">
                {formData.logo_url ? (
                  <img src={formData.logo_url} alt="Logo" className="w-full h-full object-cover" />
                ) : (
                  <Upload className="h-8 w-8 text-muted-foreground" />
                )}
              </div>
              <div className="flex-1">
                <Label htmlFor="logo_url">Logo URL</Label>
                <Input
                  id="logo_url"
                  type="url"
                  value={formData.logo_url}
                  onChange={(e) => setFormData({ ...formData, logo_url: e.target.value })}
                  placeholder="https://example.com/logo.png"
                  data-testid="input-logo-url"
                />
                <p className="text-xs text-muted-foreground mt-1">
                  Upload your logo to a service like Imgur or Cloudinary and paste the URL here
                </p>
              </div>
            </div>
            <div>
              <Label htmlFor="tagline">Tagline</Label>
              <Input
                id="tagline"
                value={formData.tagline}
                onChange={(e) => setFormData({ ...formData, tagline: e.target.value })}
                placeholder="Fresh milk delivered daily"
                data-testid="input-tagline"
              />
            </div>
          </CardContent>
        </Card>

        {/* Dairy Information */}
        <Card>
          <CardHeader>
            <CardTitle>Dairy Information</CardTitle>
            <CardDescription>Your dairy business details</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label htmlFor="dairy_name">Dairy Name</Label>
              <Input
                id="dairy_name"
                required
                value={formData.dairy_name}
                onChange={(e) => setFormData({ ...formData, dairy_name: e.target.value })}
                data-testid="input-dairy-name"
              />
            </div>
            <div>
              <Label htmlFor="address">Address</Label>
              <Textarea
                id="address"
                value={formData.address}
                onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                data-testid="input-address"
                rows={2}
              />
            </div>
            <div className="grid md:grid-cols-3 gap-4">
              <div>
                <Label htmlFor="city">City</Label>
                <Input
                  id="city"
                  value={formData.city}
                  onChange={(e) => setFormData({ ...formData, city: e.target.value })}
                  data-testid="input-city"
                />
              </div>
              <div>
                <Label htmlFor="state">State</Label>
                <Input
                  id="state"
                  value={formData.state}
                  onChange={(e) => setFormData({ ...formData, state: e.target.value })}
                  data-testid="input-state"
                />
              </div>
              <div>
                <Label htmlFor="pin_code">PIN Code</Label>
                <Input
                  id="pin_code"
                  value={formData.pin_code}
                  onChange={(e) => setFormData({ ...formData, pin_code: e.target.value })}
                  maxLength="6"
                  data-testid="input-pin"
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Contact Info */}
        <Card>
          <CardHeader>
            <CardTitle>Contact Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  data-testid="input-email"
                />
              </div>
              <div>
                <Label htmlFor="mobile">Mobile</Label>
                <Input
                  id="mobile"
                  value={formData.mobile}
                  onChange={(e) => setFormData({ ...formData, mobile: e.target.value })}
                  data-testid="input-mobile"
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Account Info (Read-only) */}
        <Card>
          <CardHeader>
            <CardTitle>Account Information</CardTitle>
            <CardDescription>Read-only system information</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-muted-foreground">Tenant ID</p>
                <p className="font-mono text-xs">{tenant?.tenant_id}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Owner Name</p>
                <p className="font-medium">{tenant?.owner_name}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Created Date</p>
                <p className="font-medium">{tenant?.created_at && new Date(tenant.created_at).toLocaleDateString('en-IN')}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Status</p>
                <p className="font-medium capitalize">{tenant?.status}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="flex justify-end">
          <Button type="submit" disabled={saving} data-testid="btn-save-profile">
            {saving ? (
              <><Loader2 className="h-4 w-4 mr-2 animate-spin" /> Saving...</>
            ) : (
              <><Save className="h-4 w-4 mr-2" /> Save Changes</>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
}
