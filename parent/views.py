from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Parent
from accountant.models import Student, Payment, Invoice
from django_daraja.mpesa.core import MpesaClient
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
import json
from decimal import Decimal, InvalidOperation


def parent_login(request):
    if request.method == 'POST':
        admission_no = request.POST.get('admission_no', '').strip()
        password = request.POST.get('password')

        # Find parent by student admission number
        try:
            parent = Parent.objects.get(student__admission_number=admission_no)
            user = authenticate(request, username=parent.user.username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back! Viewing details for {parent.student.full_name}')
                return redirect('parent_dashboard')
            else:
                messages.error(request, 'Invalid password.')
        except Parent.DoesNotExist:
            messages.error(request, 'No parent account found for this admission number.')

    return render(request, 'parent_login.html')


def parent_register(request):
    if request.method == 'POST':
        # Get form data
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        admission_number = request.POST.get('admission_number', '').strip()
        student_name = request.POST.get('student_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        relationship = request.POST.get('relationship', 'Guardian')

        # Validation
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'parent_register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'parent_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'parent_register.html')

        # Validate student exists and name matches
        try:
            student = Student.objects.get(admission_number=admission_number)

            # Check if student name matches (case insensitive)
            full_name = student.full_name.lower()
            provided_name = student_name.lower()

            # Check if provided name matches either full name, first name, or last name
            if not (provided_name in full_name or
                    student.first_name.lower() in provided_name or
                    student.last_name.lower() in provided_name):
                messages.error(request, 'Student name does not match the admission number. Please check and try again.')
                return render(request, 'parent_register.html')

            # Check if parent already registered for this student
            if Parent.objects.filter(student=student).exists():
                messages.error(request, 'A parent account already exists for this student.')
                return render(request, 'parent_register.html')

            # Create user and parent profile
            user = User.objects.create_user(username=username, email=email, password=password)
            Parent.objects.create(
                user=user,
                student=student,
                phone=phone,
                relationship=relationship
            )

            messages.success(request, 'Registration successful! Please login with your student\'s admission number.')
            return redirect('parent_login')

        except Student.DoesNotExist:
            messages.error(request, 'No student found with this admission number. Please contact the school.')
            return render(request, 'parent_register.html')
        except Exception as e:
            messages.error(request, f'Error creating account: {str(e)}')
            return render(request, 'parent_register.html')

    return render(request, 'parent_register.html')


@login_required(login_url='parent_login')
def parent_dashboard(request):
    try:
        parent = Parent.objects.get(user=request.user)
        student = parent.student
        payments = Payment.objects.filter(student=student).order_by('-payment_date')[:5]

        # Calculate financial summary
        total_fees = student.total_fees
        fees_paid = student.fees_paid
        balance = student.balance

        context = {
            'parent': parent,
            'student': student,
            'payments': payments,
            'total_fees': total_fees,
            'fees_paid': fees_paid,
            'balance': balance,
        }
        return render(request, 'parent_dashboard.html', context)
    except Parent.DoesNotExist:
        messages.error(request, 'Parent profile not found.')
        return redirect('parent_login')


def parent_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')


@login_required(login_url='parent_login')
def make_payment(request):
    try:
        parent = Parent.objects.get(user=request.user)
        student = parent.student
        
        if request.method == 'POST':
            payment_method = request.POST.get('payment_method')
            amount = request.POST.get('amount')
            description = request.POST.get('description', 'School Fees Payment')
            
            try:
                amount = Decimal(amount)
                if amount <= 0:
                    messages.error(request, 'Amount must be greater than zero.')
                    return redirect('make_payment')
                
                # Handle M-Pesa payment
                if payment_method == 'mpesa':
                    phone_number = request.POST.get('phone_number')
                    
                    # Format phone number
                    if phone_number.startswith('0'):
                        phone_number = '254' + phone_number[1:]
                    elif phone_number.startswith('7') or phone_number.startswith('1'):
                        phone_number = '254' + phone_number
                    
                    # Initialize M-Pesa client
                    try:
                        cl = MpesaClient()
                        
                        # Account reference (student admission number) - max 12 characters
                        account_reference = str(student.admission_number)[:12]
                        transaction_desc = description[:13] if description else 'School Fees'  # Max 13 characters
                        
                        # Debug: Print request parameters
                        print(f"Phone: {phone_number}")
                        print(f"Amount: {int(amount)}")
                        print(f"Account Ref: {account_reference}")
                        print(f"Transaction Desc: {transaction_desc}")
                        print(f"Callback URL: {settings.MPESA_CALLBACK_URL}")
                        
                        # Initiate STK Push
                        # Use configured callback URL for production, or placeholder for local testing
                        callback_url = settings.MPESA_CALLBACK_URL
                        
                        response = cl.stk_push(
                            phone_number=phone_number,
                            amount=int(amount),
                            account_reference=account_reference,
                            transaction_desc=transaction_desc,
                            callback_url=callback_url
                        )
                        
                        # Try to parse response
                        print(f"M-Pesa Response Type: {type(response)}")
                        print(f"M-Pesa Response: {response}")
                        
                        # Check if response is a requests Response object
                        if hasattr(response, 'status_code'):
                            print(f"Status Code: {response.status_code}")
                            try:
                                response_data = response.json()
                                print(f"Response JSON: {response_data}")
                                
                                if response.status_code == 200 and response_data.get('ResponseCode') == '0':
                                    # Create payment record immediately (pending confirmation)
                                    mpesa_receipt = response_data.get('CheckoutRequestID', 'Pending')
                                    
                                    Payment.objects.create(
                                        student=student,
                                        amount=amount,
                                        payment_method='M-Pesa',
                                        reference_number=mpesa_receipt,
                                        description=description,
                                        recorded_by=request.user
                                    )
                                    
                                    messages.success(request, 
                                        f'Payment request sent! Please check your phone and enter your M-Pesa PIN to complete the payment of KES {amount}.')
                                    # Store checkout request ID in session for tracking
                                    request.session['checkout_request_id'] = response_data.get('CheckoutRequestID')
                                    request.session['payment_amount'] = str(amount)
                                    request.session['payment_phone'] = phone_number
                                    return redirect('payment_history')
                                else:
                                    error_msg = response_data.get('errorMessage', 
                                               response_data.get('ResponseDescription', 
                                               response_data.get('CustomerMessage', 'Failed to initiate payment')))
                                    messages.error(request, f'Payment failed: {error_msg}')
                            except Exception as json_error:
                                print(f"JSON Parse Error: {json_error}")
                                print(f"Response Text: {response.text}")
                                messages.error(request, f'Payment failed: {response.text[:200]}')
                        elif hasattr(response, 'response_code'):
                            # Handle django-daraja response object
                            if response.response_code == '0':
                                # Create payment record immediately (pending confirmation)
                                mpesa_receipt = response.checkout_request_id if hasattr(response, 'checkout_request_id') else 'Pending'
                                
                                Payment.objects.create(
                                    student=student,
                                    amount=amount,
                                    payment_method='M-Pesa',
                                    reference_number=mpesa_receipt,
                                    description=description,
                                    recorded_by=request.user
                                )
                                
                                messages.success(request, 
                                    f'Payment request sent! Please check your phone and enter your M-Pesa PIN to complete the payment of KES {amount}.')
                                request.session['checkout_request_id'] = response.checkout_request_id
                                request.session['payment_amount'] = str(amount)
                                request.session['payment_phone'] = phone_number
                                return redirect('payment_history')
                            else:
                                error_msg = response.response_description if hasattr(response, 'response_description') else 'Payment failed'
                                messages.error(request, f'Payment failed: {error_msg}')
                        else:
                            messages.error(request, f'Unexpected response format: {str(response)}')
                            
                    except Exception as mpesa_error:
                        messages.error(request, f'M-Pesa Error: {str(mpesa_error)}')
                        print(f"M-Pesa Exception: {str(mpesa_error)}")  # Debug logging
                        import traceback
                        traceback.print_exc()  # Print full traceback for debugging
                
                # Handle Bank Transfer
                elif payment_method == 'bank':
                    bank_reference = request.POST.get('bank_reference', '')
                    
                    # Create pending payment record
                    Payment.objects.create(
                        student=student,
                        amount=amount,
                        payment_method='Bank Transfer',
                        reference_number=bank_reference,
                        description=description,
                        recorded_by=request.user
                    )
                    
                    messages.success(request, 
                        f'Bank payment of KES {amount} recorded. Please allow 2-3 business days for verification.')
                    return redirect('payment_history')
                
                # Handle Cash
                elif payment_method == 'cash':
                    messages.info(request, 
                        'Please visit the school finance office to complete your cash payment.')
                    return redirect('parent_dashboard')
                    
            except (ValueError, InvalidOperation):
                messages.error(request, 'Invalid amount entered.')
                return redirect('make_payment')
            except Exception as e:
                messages.error(request, f'An error occurred: {str(e)}')
                return redirect('make_payment')
        
        # GET request - show payment form
        # Calculate financial summary
        total_fees = student.total_fees
        fees_paid = student.fees_paid
        balance = student.balance
        
        # Get unpaid invoices
        unpaid_invoices = Invoice.objects.filter(
            students=student
        ).exclude(status='Paid').order_by('-created_at')

        context = {
            'parent': parent,
            'student': student,
            'total_fees': total_fees,
            'fees_paid': fees_paid,
            'balance': balance,
            'unpaid_invoices': unpaid_invoices,
        }
        return render(request, 'make_payment.html', context)
    except Parent.DoesNotExist:
        messages.error(request, 'Parent profile not found.')
        return redirect('parent_login')


@csrf_exempt
def mpesa_callback(request):
    """Handle M-Pesa payment callback"""
    if request.method == 'POST':
        try:
            # Parse the callback data
            mpesa_body = json.loads(request.body.decode('utf-8'))
            
            # Extract callback data
            result_code = mpesa_body['Body']['stkCallback']['ResultCode']
            result_desc = mpesa_body['Body']['stkCallback']['ResultDesc']
            checkout_request_id = mpesa_body['Body']['stkCallback']['CheckoutRequestID']
            
            if result_code == 0:
                # Payment successful
                callback_metadata = mpesa_body['Body']['stkCallback']['CallbackMetadata']['Item']
                
                # Extract payment details
                amount = None
                mpesa_receipt = None
                phone_number = None
                
                for item in callback_metadata:
                    if item['Name'] == 'Amount':
                        amount = item['Value']
                    elif item['Name'] == 'MpesaReceiptNumber':
                        mpesa_receipt = item['Value']
                    elif item['Name'] == 'PhoneNumber':
                        phone_number = item['Value']
                
                # Find the student based on checkout request
                # You might need to store checkout_request_id with student info
                # For now, we'll log the successful payment
                
                print(f"Payment Success: Amount={amount}, Receipt={mpesa_receipt}, Phone={phone_number}")
                
                # TODO: Create Payment record here
                # Payment.objects.create(...)
                
            else:
                # Payment failed or cancelled
                print(f"Payment Failed: {result_desc}")
            
            return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Success'})
            
        except Exception as e:
            print(f"Callback error: {str(e)}")
            return JsonResponse({'ResultCode': 1, 'ResultDesc': str(e)})
    
    return JsonResponse({'ResultCode': 1, 'ResultDesc': 'Invalid request'})


@login_required(login_url='parent_login')
def payment_history(request):
    try:
        parent = Parent.objects.get(user=request.user)
        student = parent.student
        payments = Payment.objects.filter(student=student).order_by('-payment_date')

        # Calculate financial summary
        total_fees = student.total_fees
        fees_paid = student.fees_paid
        balance = student.balance

        context = {
            'parent': parent,
            'student': student,
            'payments': payments,
            'total_fees': total_fees,
            'fees_paid': fees_paid,
            'balance': balance,
        }
        return render(request, 'payment_history.html', context)
    except Parent.DoesNotExist:
        messages.error(request, 'Parent profile not found.')
        return redirect('parent_login')


@login_required(login_url='parent_login')
def fee_balance(request):
    try:
        parent = Parent.objects.get(user=request.user)
        student = parent.student
        invoices = Invoice.objects.filter(students=student).order_by('-created_at')

        # Calculate financial summary
        total_fees = student.total_fees
        fees_paid = student.fees_paid
        balance = student.balance

        context = {
            'parent': parent,
            'student': student,
            'invoices': invoices,
            'total_fees': total_fees,
            'fees_paid': fees_paid,
            'balance': balance,
        }
        return render(request, 'fee_balance.html', context)
    except Parent.DoesNotExist:
        messages.error(request, 'Parent profile not found.')
        return redirect('parent_login')
