import React from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion';

export default function SupportPage() {
  const faqs = [
    {
      question: 'How do I add a new collector?',
      answer: 'Go to the Collectors page and click the "Add Collector" button. Fill in their details and they will receive login credentials via email.'
    },
    {
      question: 'How do I renew my subscription?',
      answer: 'Visit the Subscription page and click the "Renew Now" button. You can pay online using Razorpay.'
    },
    {
      question: 'Can I change my plan?',
      answer: 'Yes, you can upgrade or downgrade your plan from the Subscription page at any time.'
    }
  ];

  return (
    <div className="space-y-8" data-testid="support-page">
      <div>
        <h1 className="text-4xl font-bold mb-2">Support</h1>
        <p className="text-muted-foreground">Get help and find answers</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Frequently Asked Questions</CardTitle>
        </CardHeader>
        <CardContent>
          <Accordion type="single" collapsible>
            {faqs.map((faq, index) => (
              <AccordionItem key={index} value={`item-${index}`}>
                <AccordionTrigger>{faq.question}</AccordionTrigger>
                <AccordionContent>{faq.answer}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Contact Us</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <p className="text-sm text-muted-foreground mb-1">Email</p>
            <p className="font-medium">support@shritech.com</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground mb-1">Phone</p>
            <p className="font-medium">+91 9876543210</p>
          </div>
          <div>
            <p className="text-sm text-muted-foreground mb-1">WhatsApp</p>
            <p className="font-medium">+91 9876543210</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
