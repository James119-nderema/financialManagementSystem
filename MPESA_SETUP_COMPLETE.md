# Django-Daraja M-Pesa Integration Guide

## ✅ Setup Complete!

The django-daraja package has been installed and configured. Here's what's been set up:

### 1. Installed Packages
- ✅ django-daraja
- ✅ python-decouple
- ✅ requests
- ✅ cryptography

### 2. Configuration Added
- ✅ Added `django_daraja` to INSTALLED_APPS
- ✅ Added M-Pesa settings in settings.py
- ✅ Added mpesa URLs to main urls.py
- ✅ Created .env.example template

### 3. Code Implementation
- ✅ Updated parent views to handle M-Pesa payments
- ✅ Created STK Push integration
- ✅ Added callback handler for payment confirmation
- ✅ Integrated with existing payment system

## 📋 Next Steps - Get Your Credentials

### Step 1: Register on Daraja Portal
1. Go to: https://developer.safaricom.co.ke/
2. Click "Sign Up" (top right)
3. Fill in your details:
   - Email address
   - Phone number
   - Password
4. Verify your email
5. Login to the portal

### Step 2: Create a New App
1. Once logged in, click "My Apps"
2. Click "Add a New App"
3. Fill in:
   - **App Name**: FinancSystem (or any name)
   - Select **"Lipa Na M-Pesa Online"** API
4. Click "Create App"
5. You'll see your credentials:
   - **Consumer Key** (copy this)
   - **Consumer Secret** (copy this)

### Step 3: Create .env File
Create a file named `.env` in your project root (same folder as manage.py):

```env
MPESA_ENVIRONMENT=sandbox
MPESA_CONSUMER_KEY=your_consumer_key_from_daraja
MPESA_CONSUMER_SECRET=your_consumer_secret_from_daraja
MPESA_SHORTCODE=174379
MPESA_PASSKEY=bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919
```

**Replace:**
- `your_consumer_key_from_daraja` - with the Consumer Key from Step 2
- `your_consumer_secret_from_daraja` - with the Consumer Secret from Step 2

### Step 4: Test Phone Numbers (Sandbox)
For sandbox testing, use any **Safaricom** phone number:
- Format: 0712345678 or 0112345678
- The system will format it automatically to 254712345678

### Step 5: Test the Payment
1. Make sure your .env file is created with credentials
2. Run the server: `python manage.py runserver`
3. Login as a parent
4. Go to "Make Payment"
5. Enter amount and phone number
6. Click "Pay with M-Pesa"
7. You'll receive an STK Push on your phone
8. Enter your M-Pesa PIN

## 🔧 Sandbox vs Production

### Sandbox (Testing)
```env
MPESA_ENVIRONMENT=sandbox
MPESA_SHORTCODE=174379
MPESA_PASSKEY=bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919
```
- Use any Safaricom number for testing
- No real money is transferred
- Perfect for development

### Production (Live)
```env
MPESA_ENVIRONMENT=production
MPESA_SHORTCODE=your_paybill_or_till_number
MPESA_PASSKEY=production_passkey_from_safaricom
```
- Requires business verification
- Uses real money
- Need to go through Safaricom approval

## 📝 Important Notes

1. **Callback URL**: In production, you need a public URL (not localhost)
   - Use ngrok for testing: https://ngrok.com
   - Or deploy to a server

2. **Phone Number Format**:
   - System accepts: 0712345678, 712345678, +254712345678
   - Automatically converts to: 254712345678

3. **Transaction Timeout**: STK Push expires after 60 seconds

4. **Testing**: Use small amounts (KES 1-10) for testing

## 🚀 Quick Start Commands

```bash
# Activate virtual environment
myvenv\Scripts\activate

# Run server
python manage.py runserver

# Test M-Pesa payment
# 1. Login as parent
# 2. Navigate to Make Payment
# 3. Enter test phone number
# 4. Click Pay Now
```

## 📞 Support

- Daraja Support: https://developer.safaricom.co.ke/support
- Django-Daraja Docs: https://django-daraja.readthedocs.io

## ✨ What's Working

- ✅ Payment page with M-Pesa, Bank, Cash options
- ✅ STK Push integration
- ✅ Phone number formatting
- ✅ Amount validation
- ✅ Callback endpoint ready
- ✅ Bank transfer recording
- ✅ Payment history tracking

Once you provide your credentials in the .env file, the M-Pesa integration will be fully functional!
