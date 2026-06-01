# Shritech Digital - Product Requirements Document

## Original Problem Statement
Build "Shritech Digital" - a SaaS web application for managing dairy owners with onboarding, subscription management, and collector management.

## Tech Stack
- **Frontend:** React 19 + TailwindCSS + Shadcn UI + Recharts
- **Backend:** FastAPI + Motor (async MongoDB)
- **Database:** MongoDB
- **Auth:** Firebase Auth (project: dairybook-42e1f)
- **Payment:** Razorpay (test keys configured)
- **Email:** Resend (configured)

## User Personas
1. **Super Admin** - Platform owner (admin@shritech.com)
2. **Dairy Admin** - Tenant owner
3. **Collectors** - Mobile-only (Android app)

## Core Pricing
- ₹1000 one-time setup fee
- Basic ₹100/mo | Super ₹500/mo | Enterprise ₹1000/mo

## What's Been Implemented (Feb 2026) ✅

### Backend (Complete)
- ✅ All 30+ API endpoints under /api/ prefix
- ✅ Firebase Admin SDK with authentication
- ✅ Razorpay payment integration
- ✅ Resend email service
- ✅ MongoDB models for tenants, users, subscriptions, collectors, plans, payments, support tickets
- ✅ Firebase auth middleware (`require_super_admin`, `require_dairy_admin`, `get_current_user`)
- ✅ Multi-tenant isolation on collectors and tenants routes
- ✅ Database seeded with 3 plans + super admin user
- ✅ **54/54 tests PASSED (100%)** including auth-protected endpoints

### Frontend (Complete)
- ✅ Beautiful landing page (Organic & Earthy design)
- ✅ Signup with Indian state dropdown
- ✅ Login + Forgot Password (Firebase Auth)
- ✅ Payment setup (Razorpay integration)
- ✅ Payment success page
- ✅ **Dairy Admin Dashboard:**
  - Home with stats and subscription status
  - Collectors management (CRUD)
  - Subscription page (with renew/upgrade flow + payment history)
  - Profile editor (logo URL, dairy info, contact)
  - Support page with FAQ
- ✅ **Super Admin Dashboard:**
  - Overview with 4 stats cards
  - Charts: Monthly revenue line, Payment count bars, Subscription status pie
  - Tenants list with search + status filter
  - Tenant detail page with suspend/activate actions
  - Subscriptions list with status filter
  - Revenue analytics with CSV export
  - Plans management view
  - Platform settings
- ✅ Axios interceptor for automatic Firebase token injection
- ✅ Protected routes with role-based access
- ✅ data-testid on every interactive element

### Verified End-to-End
- ✅ Super admin login works
- ✅ Dashboard shows real data (8 tenants from tests)
- ✅ Tenants list page displays all tenants
- ✅ Sidebar navigation works
- ✅ Beautiful UI matching design guidelines

## Credentials
- **Super Admin:** admin@shritech.com / ShritechAdmin@2026
- **Firebase Project:** dairybook-42e1f
- **Razorpay Test Key:** rzp_test_SwRKgcEtiFDy5Z

## Prioritized Backlog

### P0 (Done)
- ✅ All integrations configured
- ✅ Auth middleware on protected endpoints
- ✅ Full end-to-end flow tested

### P1 (Done)
- ✅ Complete Subscription page with renew/upgrade
- ✅ Profile editor with logo URL
- ✅ Super admin tenant details with suspend/activate
- ✅ Charts on Super Admin dashboard
- ✅ Firebase auth middleware on protected backend endpoints

### P2 (Nice-to-have)
1. Subscription renewal reminders (cron + Resend emails)
2. Email templates customization
3. Logo file upload (currently URL-only) — integrate Firebase Storage or object storage
4. Plan management UI (edit/create/deactivate)
5. Platform settings editor UI
6. Mobile-responsive optimizations
7. PDF receipt generation
8. WhatsApp notifications
9. Multi-language support (Hindi)
10. Customer-facing data sync from Android app

## Notes
- Firebase Email/Password auth must be enabled in console (done by user)
- Razorpay test card: 4111 1111 1111 1111
- Public URL: https://00ae1c49-ccbf-4e4d-bec5-9710e094f90a.preview.emergentagent.com
