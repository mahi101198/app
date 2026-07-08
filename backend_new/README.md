# DairyBook FastAPI Backend Application

This is the Python-based FastAPI backend application for the DairyBook platform. It interfaces with the Firebase Admin SDK to handle user accounts, role-based authorization, subscriptions, and integrations with Razorpay and Resend.

---

## 🚀 Setup & Installation

Follow these steps to run the application locally:

### 1. Configure Credentials & Environment
* Copy `.env.example` to `.env`:
  ```bash
  cp .env.example .env
  ```
* Generate a service account key JSON from your Firebase Console under **Project Settings** ➡️ **Service accounts** ➡️ **Generate new private key**.
* Download it, rename it to `firebase-admin.json`, and place it in this directory.

### 2. Set Up Virtual Environment & Dependencies
Ensure you are running Python 3.10+:
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Windows CMD: venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt
```

### 3. Create Super Admin Profile (Required First Run)
Run the following script to create a super admin account in Firebase Authentication and populate its reference profile in Firestore:
```bash
python create_super_admin.py
```

### 4. Run Development Server
Start the local server using Uvicorn:
```bash
uvicorn main:app --reload
```
The server will start running on [http://localhost:8000](http://localhost:8000). You can access the auto-generated interactive swagger docs at `http://localhost:8000/docs`.
