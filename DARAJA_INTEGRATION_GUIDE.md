# M-Pesa Daraja API Integration Guide

## Step 1: Register on Safaricom Daraja Portal

1. Visit https://developer.safaricom.co.ke/
2. Click "Sign Up" or "Login"
3. Complete registration and verify your email
4. Login to the developer portal

## Step 2: Create an App

1. Click on "My Apps" in the dashboard
2. Click "Add a New App"
3. Fill in the app details:
   - App Name: FinancSystem Payment
   - Select APIs: Choose "Lipa Na M-Pesa Online"
4. Click "Create App"
5. You'll receive:
   - **Consumer Key**
   - **Consumer Secret**
   - Save these securely!

## Step 3: Go Live Checklist

For Testing (Sandbox):
- Use sandbox credentials from the portal
- Test phone numbers: Any Safaricom number

For Production (Live):
- Complete KYC verification
- Submit business documents
- Get Till/Paybill number
- Receive production credentials

## Step 4: Install Required Packages

Run in terminal:
```bash
pip install requests python-decouple
```

Update requirements.txt:
```
requests==2.31.0
python-decouple==3.8
```

## Step 5: Environment Configuration

Create a `.env` file in the project root:
```env
# M-Pesa Daraja API Credentials (Sandbox)
MPESA_ENVIRONMENT=sandbox
MPESA_CONSUMER_KEY=your_consumer_key_here
MPESA_CONSUMER_SECRET=your_consumer_secret_here
MPESA_SHORTCODE=174379
MPESA_PASSKEY=your_passkey_here
MPESA_CALLBACK_URL=https://yourdomain.com/parent/mpesa-callback/

# For Production, change to:
# MPESA_ENVIRONMENT=production
# MPESA_SHORTCODE=your_paybill_or_till_number
```

## Step 6: Getting Your Passkey

**Sandbox Passkey (for testing):**
```
bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919
```

**For Production:**
- Request from Safaricom after going live
- Will be sent to your registered email

## Step 7: Create M-Pesa Utility Module

Create file: `accountant/mpesa_utils.py`

```python
import requests
import base64
from datetime import datetime
from decouple import config
import json


class MpesaClient:
    def __init__(self):
        self.environment = config('MPESA_ENVIRONMENT', default='sandbox')
        self.consumer_key = config('MPESA_CONSUMER_KEY')
        self.consumer_secret = config('MPESA_CONSUMER_SECRET')
        self.shortcode = config('MPESA_SHORTCODE')
        self.passkey = config('MPESA_PASSKEY')
        self.callback_url = config('MPESA_CALLBACK_URL')
        
        # API URLs
        if self.environment == 'sandbox':
            self.base_url = 'https://sandbox.safaricom.co.ke'
        else:
            self.base_url = 'https://api.safaricom.co.ke'
    
    def get_access_token(self):
        """Generate access token"""
        url = f'{self.base_url}/oauth/v1/generate?grant_type=client_credentials'
        
        # Create basic auth string
        auth_string = f'{self.consumer_key}:{self.consumer_secret}'
        auth_bytes = auth_string.encode('ascii')
        base64_bytes = base64.b64encode(auth_bytes)
        base64_string = base64_bytes.decode('ascii')
        
        headers = {
            'Authorization': f'Basic {base64_string}'
        }
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            return response.json()['access_token']
        except Exception as e:
            print(f"Error getting access token: {e}")
            return None
    
    def generate_password(self, timestamp):
        """Generate password for STK push"""
        data_to_encode = f'{self.shortcode}{self.passkey}{timestamp}'
        encoded = base64.b64encode(data_to_encode.encode())
        return encoded.decode('utf-8')
    
    def stk_push(self, phone_number, amount, account_reference, transaction_desc):
        """Initiate STK Push"""
        access_token = self.get_access_token()
        if not access_token:
            return {'success': False, 'message': 'Failed to get access token'}
        
        # Format phone number
        if phone_number.startswith('0'):
            phone_number = '254' + phone_number[1:]
        elif phone_number.startswith('+'):
            phone_number = phone_number[1:]
        elif phone_number.startswith('7') or phone_number.startswith('1'):
            phone_number = '254' + phone_number
        
        # Generate timestamp and password
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = self.generate_password(timestamp)
        
        # API endpoint
        url = f'{self.base_url}/mpesa/stkpush/v1/processrequest'
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(float(amount)),
            'PartyA': phone_number,
            'PartyB': self.shortcode,
            'PhoneNumber': phone_number,
            'CallBackURL': self.callback_url,
            'AccountReference': account_reference,
            'TransactionDesc': transaction_desc
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return {
                'success': True,
                'data': response.json()
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'message': str(e),
                'response': response.json() if response else None
            }
    
    def query_transaction(self, checkout_request_id):
        """Query STK Push transaction status"""
        access_token = self.get_access_token()
        if not access_token:
            return {'success': False, 'message': 'Failed to get access token'}
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = self.generate_password(timestamp)
        
        url = f'{self.base_url}/mpesa/stkpushquery/v1/query'
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'BusinessShortCode': self.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'CheckoutRequestID': checkout_request_id
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return {
                'success': True,
                'data': response.json()
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'message': str(e)
            }
```

## Step 8: Update Django Settings

Add to `settings.py`:

```python
# Load environment variables
from decouple import config

# M-Pesa Configuration
MPESA_ENVIRONMENT = config('MPESA_ENVIRONMENT', default='sandbox')
MPESA_CONSUMER_KEY = config('MPESA_CONSUMER_KEY', default='')
MPESA_CONSUMER_SECRET = config('MPESA_CONSUMER_SECRET', default='')
MPESA_SHORTCODE = config('MPESA_SHORTCODE', default='')
MPESA_PASSKEY = config('MPESA_PASSKEY', default='')
MPESA_CALLBACK_URL = config('MPESA_CALLBACK_URL', default='')
```

## Step 9: Create M-Pesa Transaction Model

Add to `accountant/models.py`:

```python
class MpesaTransaction(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Success', 'Success'),
        ('Failed', 'Failed'),
        ('Cancelled', 'Cancelled'),
    ]
    
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    merchant_request_id = models.CharField(max_length=100)
    checkout_request_id = models.CharField(max_length=100, unique=True)
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    account_reference = models.CharField(max_length=50)
    transaction_desc = models.CharField(max_length=200)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    result_desc = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.checkout_request_id} - {self.status}"
```

## Step 10: Testing Credentials (Sandbox)

Use these for testing:
```
Consumer Key: Get from your app
Consumer Secret: Get from your app
Shortcode: 174379
Passkey: bfb279f9aa9bdbcf158e97dd71a467cd2e0c893059b10f78e6b72ada1ed2c919
Test Phone: Any Safaricom number (07XXXXXXXX or 01XXXXXXXX)
```

## Next Steps:

1. ✅ Payment page created
2. ⏳ Set up .env file with credentials
3. ⏳ Create mpesa_utils.py
4. ⏳ Update models with MpesaTransaction
5. ⏳ Update views to handle M-Pesa payment
6. ⏳ Create callback endpoint
7. ⏳ Test with sandbox

Would you like me to proceed with implementing the M-Pesa integration in the views?
