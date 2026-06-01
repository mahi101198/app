import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { CheckCircle } from 'lucide-react';

export default function PaymentSuccessPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-8">
      <div className="max-w-md w-full text-center">
        <div className="mb-8">
          <CheckCircle className="h-20 w-20 text-primary mx-auto mb-6" />
          <h1 className="text-4xl font-bold mb-4">Welcome to Shritech Digital!</h1>
          <p className="text-lg text-muted-foreground">
            Your account has been successfully created and activated.
          </p>
        </div>

        <div className="bg-accent p-6 rounded-lg mb-8 text-left">
          <h3 className="font-semibold mb-4">What's Next?</h3>
          <ol className="space-y-3 text-sm">
            <li className="flex items-start">
              <span className="bg-primary text-primary-foreground rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">1</span>
              <span>Download the Shritech Digital mobile app for your collectors</span>
            </li>
            <li className="flex items-start">
              <span className="bg-primary text-primary-foreground rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">2</span>
              <span>Add collectors from your dashboard</span>
            </li>
            <li className="flex items-start">
              <span className="bg-primary text-primary-foreground rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">3</span>
              <span>Share login credentials with your collectors</span>
            </li>
            <li className="flex items-start">
              <span className="bg-primary text-primary-foreground rounded-full w-6 h-6 flex items-center justify-center mr-3 flex-shrink-0">4</span>
              <span>Start collecting milk digitally!</span>
            </li>
          </ol>
        </div>

        <div className="space-y-4">
          <Button
            onClick={() => navigate('/dashboard')}
            size="lg"
            className="w-full"
            data-testid="btn-go-dashboard"
          >
            Go to Dashboard
          </Button>
          <Button
            variant="outline"
            size="lg"
            className="w-full"
            onClick={() => window.open('https://play.google.com/store/apps/details?id=com.shritech.dairy', '_blank')}
            data-testid="btn-download-app"
          >
            Download Mobile App
          </Button>
        </div>
      </div>
    </div>
  );
}
