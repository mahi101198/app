import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export default function ProfilePage() {
  return (
    <div className="space-y-8" data-testid="profile-page">
      <div>
        <h1 className="text-4xl font-bold mb-2">Dairy Profile</h1>
        <p className="text-muted-foreground">Manage your dairy information</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Profile Information</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">Profile details will be displayed here</p>
        </CardContent>
      </Card>
    </div>
  );
}
