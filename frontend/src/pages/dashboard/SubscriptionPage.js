import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

export default function SubscriptionPage() {
  return (
    <div className="space-y-8" data-testid="subscription-page">
      <div>
        <h1 className="text-4xl font-bold mb-2">Subscription</h1>
        <p className="text-muted-foreground">Manage your plan and billing</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Current Plan</CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">Subscription details will be displayed here</p>
        </CardContent>
      </Card>
    </div>
  );
}
