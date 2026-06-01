# Shritech Digital - Product Requirements Document

## Original Problem Statement
Build "Shritech Digital" - a SaaS web application for managing dairy owners with onboarding, subscription management, and collector management. The web app acts as the control plane, while a separate Android app is the operational plane for collectors.

## Tech Stack (User Confirmed)
- **Frontend:** React 19 + TailwindCSS + Shadcn UI
- **Backend:** FastAPI + Motor (async MongoDB)
- **Database:** MongoDB
- **Auth:** Firebase Auth (shared with Android app)
- **Payment:** Razorpay (test keys for development)
- **Email:** Resend (transactional emails)

## User Personas
1. **Super Admin** - Platform owner who manages all tenants, subscriptions, and revenue
2. **Dairy Admin** - Tenant owner who manages their dairy, collectors, and subscription
3. **Collectors** - Mobile-only users (Android app), not on web

## Core Requirements (Static)
- ₹1000 one-time setup fee for new dairy owners
- 3 subscription tiers: Basic (₹100/mo), Super (₹500/mo), Enterprise (₹1000/mo)
- Multi-tenant architecture with role-based access control
- Firebase Auth shared between web and Android apps

## What's Been Implemented (as of Feb 2026)

### Backend (FastAPI + MongoDB) ✅
- ✅ Full project structure with routes/, models, database modules
- ✅ MongoDB models for tenants, auth_users, subscriptions, collectors, plans, payments, support_tickets
- ✅ Firebase Admin SDK integration (requires firebase-admin.json)
- ✅ Razorpay payment integration with order creation, verification, webhooks
- ✅ Resend email integration for collector invites
- ✅ All API routes under /api prefix
- ✅ Authentication endpoints: register, verify-token, get user
- ✅ Tenant management: profile CRUD, stats, logo upload
- ✅ Collector management: create, list, update, deactivate
- ✅ Subscription management: current sub, history, plans, create
- ✅ Payment endpoints: create-order, verify, webhook
- ✅ Support tickets: create, list
- ✅ Super admin endpoints: stats, tenants list/details, status update, subscriptions, revenue analytics, plan management
- ✅ Database seeded with 3 default plans
- ✅ 18/18 backend API tests passing

### Frontend (React + Shadcn UI) ✅
- ✅ Beautiful landing page with hero, features, pricing (3 plans), footer
- ✅ Signup page with full Indian state dropdown, validation
- ✅ Login page with Firebase Auth integration
- ✅ Forgot password page
- ✅ Payment setup page with Razorpay integration
- ✅ Payment success page with next steps
- ✅ Dashboard layout with sidebar navigation
- ✅ Dashboard home with stats cards
- ✅ Collectors management page (add, list, activate/deactivate)
- ✅ Subscription page (placeholder)
- ✅ Profile page (placeholder)
- ✅ Support page with FAQ accordion
- ✅ Super admin dashboard with stats
- ✅ Protected routes with auth context
- ✅ Design guidelines applied (Outfit/Manrope fonts, green primary color)
- ✅ data-testid on all interactive elements

## Prioritized Backlog

### P0 (Required for production)
1. **Provide Firebase credentials** - User needs to create Firebase project and provide firebase-admin.json + web SDK keys
2. **Provide real Razorpay keys** - User needs to register on Razorpay and provide live/test API keys
3. **Provide Resend API key** - For sending collector invitation emails

### P1 (Important features)
1. Full Subscription management page (renew, upgrade, payment history)
2. Full Profile management page (edit details, upload logo)
3. Super admin: tenant detail view with actions (suspend, extend subscription)
4. Super admin: revenue dashboard with charts (recharts)
5. Super admin: subscription bulk actions (send renewal reminders)
6. Super admin: plan management UI
7. Super admin: platform settings UI
8. Auth middleware on protected routes (currently endpoints are public for testing)

### P2 (Nice-to-have)
1. Subscription renewal automation (auto-charge or reminders)
2. Email templates customization in super admin settings
3. CSV export for revenue/tenants data
4. Charts on super admin dashboard (recharts)
5. Tenant search and filtering UI
6. Mobile-responsive optimizations
7. PDF receipt generation for payments

## Next Tasks
1. Get Firebase credentials from user
2. Get Razorpay keys from user  
3. Get Resend API key from user
4. Complete remaining P1 dashboard pages
5. Add charts to super admin dashboard
6. End-to-end testing after credentials are provided
