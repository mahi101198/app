import React from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export default function SettingsPage() {
  return (
    <div className="space-y-8" data-testid="settings-page">
      <div>
        <h1 className="text-4xl font-bold mb-2">Platform Settings</h1>
        <p className="text-muted-foreground">Configure global platform settings</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Support Contact</CardTitle>
          <CardDescription>Default support information shown to tenants</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div><p className="text-muted-foreground">Email</p><p className="font-medium">support@shritech.com</p></div>
          <div><p className="text-muted-foreground">Phone</p><p className="font-medium">+91 9876543210</p></div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Subscription Settings</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div><p className="text-muted-foreground">Grace Period (Days)</p><p className="font-medium">7</p></div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>App Download</CardTitle>
        </CardHeader>
        <CardContent className="text-sm">
          <p className="text-muted-foreground">Mobile App Link</p>
          <p className="font-medium break-all">https://play.google.com/store/apps/details?id=com.shritech.dairy</p>
        </CardContent>
      </Card>
    </div>
  );
}
