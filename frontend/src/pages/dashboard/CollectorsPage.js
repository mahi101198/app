import React, { useEffect, useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { toast } from 'sonner';
import { Plus, UserX, UserCheck } from 'lucide-react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function CollectorsPage() {
  const { userDetails } = useAuth();
  const [collectors, setCollectors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    mobile: ''
  });

  useEffect(() => {
    fetchCollectors();
  }, [userDetails]);

  const fetchCollectors = async () => {
    try {
      if (!userDetails?.tenant_id) return;
      const response = await axios.get(`${API}/collectors/list/${userDetails.tenant_id}`);
      setCollectors(response.data.collectors);
    } catch (error) {
      console.error('Error fetching collectors:', error);
      toast.error('Failed to load collectors');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCollector = async (e) => {
    e.preventDefault();
    
    try {
      await axios.post(`${API}/collectors/create?tenant_id=${userDetails.tenant_id}`, formData);
      toast.success('Collector created successfully! Credentials sent via email.');
      setDialogOpen(false);
      setFormData({ name: '', email: '', mobile: '' });
      fetchCollectors();
    } catch (error) {
      console.error('Error creating collector:', error);
      toast.error(error.response?.data?.detail || 'Failed to create collector');
    }
  };

  const toggleCollectorStatus = async (uid, currentStatus) => {
    try {
      await axios.put(`${API}/collectors/update/${uid}`, {
        is_active: !currentStatus
      });
      toast.success(`Collector ${!currentStatus ? 'activated' : 'deactivated'} successfully`);
      fetchCollectors();
    } catch (error) {
      console.error('Error updating collector:', error);
      toast.error('Failed to update collector status');
    }
  };

  return (
    <div className="space-y-8" data-testid="collectors-page">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold mb-2">Collectors</h1>
          <p className="text-muted-foreground">
            Manage your milk collection team
          </p>
        </div>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button data-testid="btn-add-collector">
              <Plus className="h-4 w-4 mr-2" />
              Add Collector
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add New Collector</DialogTitle>
              <DialogDescription>
                Create a new collector account. Login credentials will be sent via email.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleCreateCollector} className="space-y-4">
              <div>
                <Label htmlFor="name">Full Name</Label>
                <Input
                  id="name"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  data-testid="input-collector-name"
                  placeholder="John Doe"
                />
              </div>
              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  required
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  data-testid="input-collector-email"
                  placeholder="john@example.com"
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
                    required
                    value={formData.mobile}
                    onChange={(e) => setFormData({ ...formData, mobile: e.target.value })}
                    data-testid="input-collector-mobile"
                    placeholder="9876543210"
                    className="rounded-l-none"
                    maxLength="10"
                  />
                </div>
              </div>
              <Button type="submit" className="w-full" data-testid="btn-submit-collector">
                Create Collector
              </Button>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>All Collectors ({collectors.length})</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <p className="text-center text-muted-foreground py-8">Loading...</p>
          ) : collectors.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-muted-foreground mb-4">No collectors added yet</p>
              <Button onClick={() => setDialogOpen(true)} variant="outline">
                <Plus className="h-4 w-4 mr-2" />
                Add Your First Collector
              </Button>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Mobile</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {collectors.map((collector) => (
                  <TableRow key={collector.uid} data-testid="collector-row">
                    <TableCell className="font-medium">{collector.name}</TableCell>
                    <TableCell>{collector.email}</TableCell>
                    <TableCell>+91 {collector.mobile}</TableCell>
                    <TableCell>
                      <Badge variant={collector.is_active ? 'default' : 'secondary'}>
                        {collector.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => toggleCollectorStatus(collector.uid, collector.is_active)}
                        data-testid="btn-toggle-status"
                      >
                        {collector.is_active ? (
                          <UserX className="h-4 w-4" />
                        ) : (
                          <UserCheck className="h-4 w-4" />
                        )}
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
