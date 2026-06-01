import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Check } from 'lucide-react';

export default function LandingPage() {
  const navigate = useNavigate();

  const features = [
    {
      title: 'Digital Collection Tracking',
      description: 'Track milk collections in real-time with mobile app integration',
      icon: '📊'
    },
    {
      title: 'Automated Payments',
      description: 'Manage customer payments and generate bills automatically',
      icon: '💳'
    },
    {
      title: 'PDF Bills & Reports',
      description: 'Generate professional PDF bills and detailed analytics',
      icon: '📄'
    },
    {
      title: 'Multi-Collector Management',
      description: 'Manage multiple collectors with role-based access',
      icon: '👥'
    }
  ];

  const plans = [
    {
      name: 'Basic',
      price: '₹100',
      period: '/month',
      features: [
        'Up to 5 collectors',
        'Up to 100 customers',
        'Digital collection tracking',
        'Basic reports',
        'Email support'
      ]
    },
    {
      name: 'Super',
      price: '₹500',
      period: '/month',
      popular: true,
      features: [
        'Up to 15 collectors',
        'Up to 500 customers',
        'Advanced analytics',
        'PDF bill generation',
        'Priority support',
        'Custom branding'
      ]
    },
    {
      name: 'Enterprise',
      price: '₹1000',
      period: '/month',
      features: [
        'Unlimited collectors',
        'Unlimited customers',
        'All features included',
        'Dedicated support',
        'API access',
        'Custom integrations'
      ]
    }
  ];

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation */}
      <nav className="backdrop-blur-xl bg-white/70 border-b border-white/40 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <img 
                src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/898f70e2796cc36408c623cf28bf79c8ae6dd1a3d570da80d01967966caedbdc.png" 
                alt="Shritech Digital"
                className="h-10 w-10"
              />
              <span className="text-xl font-bold text-foreground">Shritech Digital</span>
            </div>
            <div className="flex space-x-4">
              <Button 
                variant="ghost" 
                onClick={() => navigate('/login')}
                data-testid="nav-login-btn"
              >
                Login
              </Button>
              <Button 
                onClick={() => navigate('/signup')}
                data-testid="nav-signup-btn"
                className="bg-primary hover:bg-primary/90"
              >
                Get Started
              </Button>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative py-20 overflow-hidden">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-8">
              <h1 className="text-4xl sm:text-5xl lg:text-6xl tracking-tight font-bold text-foreground">
                Manage Your Dairy <span className="text-primary">Digitally</span>
              </h1>
              <p className="text-lg leading-relaxed text-muted-foreground">
                Complete digital solution for dairy owners. Track collections, manage payments, 
                generate bills, and maintain accounts - all from one powerful platform.
              </p>
              <div className="flex flex-col sm:flex-row gap-4">
                <Button 
                  size="lg" 
                  onClick={() => navigate('/signup')}
                  data-testid="hero-get-started-btn"
                  className="bg-primary hover:bg-primary/90 text-lg px-8 py-6"
                >
                  Get Started - Only ₹1000 Setup
                </Button>
                <Button 
                  size="lg" 
                  variant="outline"
                  data-testid="hero-learn-more-btn"
                  className="text-lg px-8 py-6"
                >
                  Learn More
                </Button>
              </div>
              <div className="flex items-center space-x-6 text-sm text-muted-foreground">
                <div className="flex items-center space-x-2">
                  <Check className="h-5 w-5 text-primary" />
                  <span>No credit card required</span>
                </div>
                <div className="flex items-center space-x-2">
                  <Check className="h-5 w-5 text-primary" />
                  <span>Free setup support</span>
                </div>
              </div>
            </div>
            <div className="relative">
              <img 
                src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/3b402373ce0c867691eb9afacbe746269b8a8a56b1301d54485d12601f54c1b6.png"
                alt="Dairy Management"
                className="w-full h-auto rounded-lg"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 bg-muted">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-2xl sm:text-3xl lg:text-4xl tracking-tight font-semibold mb-4">
              Everything You Need to Manage Your Dairy
            </h2>
            <p className="text-base leading-relaxed text-muted-foreground max-w-2xl mx-auto">
              Comprehensive features designed specifically for dairy businesses in India
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, index) => (
              <div 
                key={index}
                className="bg-card p-6 rounded-lg border border-border hover:-translate-y-1 transition-transform duration-200"
                data-testid={`feature-card-${index}`}
              >
                <div className="text-4xl mb-4">{feature.icon}</div>
                <h3 className="text-xl sm:text-2xl font-semibold mb-2">{feature.title}</h3>
                <p className="text-base leading-relaxed text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Section */}
      <section className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-2xl sm:text-3xl lg:text-4xl tracking-tight font-semibold mb-4">
              Simple, Transparent Pricing
            </h2>
            <p className="text-base leading-relaxed text-muted-foreground max-w-2xl mx-auto">
              Choose the plan that fits your dairy business. ₹1000 one-time setup fee applies to all plans.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {plans.map((plan, index) => (
              <div 
                key={index}
                className={`relative bg-card rounded-lg p-8 border ${
                  plan.popular ? 'border-primary shadow-lg scale-105' : 'border-border'
                }`}
                data-testid={`pricing-card-${index}`}
              >
                {plan.popular && (
                  <div className="absolute -top-4 left-1/2 -translate-x-1/2">
                    <span className="bg-primary text-primary-foreground px-4 py-1 rounded-full text-sm font-medium">
                      Most Popular
                    </span>
                  </div>
                )}
                <div className="text-center mb-6">
                  <h3 className="text-xl sm:text-2xl font-semibold mb-2">{plan.name}</h3>
                  <div className="flex items-baseline justify-center">
                    <span className="text-4xl font-bold">{plan.price}</span>
                    <span className="text-muted-foreground ml-1">{plan.period}</span>
                  </div>
                </div>
                <ul className="space-y-3 mb-8">
                  {plan.features.map((feature, fIndex) => (
                    <li key={fIndex} className="flex items-start">
                      <Check className="h-5 w-5 text-primary mr-2 flex-shrink-0 mt-0.5" />
                      <span className="text-sm">{feature}</span>
                    </li>
                  ))}
                </ul>
                <Button 
                  className="w-full"
                  variant={plan.popular ? 'default' : 'outline'}
                  onClick={() => navigate('/signup')}
                  data-testid={`pricing-select-${index}`}
                >
                  Get Started
                </Button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-muted py-12 border-t">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid md:grid-cols-3 gap-8">
            <div>
              <div className="flex items-center space-x-3 mb-4">
                <img 
                  src="https://static.prod-images.emergentagent.com/jobs/d92a14ce-7d8d-4343-86a4-8f03db7253d4/images/898f70e2796cc36408c623cf28bf79c8ae6dd1a3d570da80d01967966caedbdc.png" 
                  alt="Shritech Digital"
                  className="h-8 w-8"
                />
                <span className="text-lg font-bold">Shritech Digital</span>
              </div>
              <p className="text-sm text-muted-foreground">
                Empowering dairy businesses across India with digital solutions.
              </p>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Contact</h4>
              <div className="space-y-2 text-sm text-muted-foreground">
                <p>Email: support@shritech.com</p>
                <p>Phone: +91 9876543210</p>
              </div>
            </div>
            <div>
              <h4 className="font-semibold mb-4">Quick Links</h4>
              <div className="space-y-2 text-sm">
                <button 
                  onClick={() => navigate('/login')}
                  className="block text-muted-foreground hover:text-primary"
                  data-testid="footer-login-link"
                >
                  Login
                </button>
                <button 
                  onClick={() => navigate('/signup')}
                  className="block text-muted-foreground hover:text-primary"
                  data-testid="footer-signup-link"
                >
                  Sign Up
                </button>
              </div>
            </div>
          </div>
          <div className="mt-8 pt-8 border-t border-border text-center text-sm text-muted-foreground">
            <p>© 2026 Shritech Digital. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
