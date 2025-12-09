from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Parent
from accountant.models import Student, Payment, Invoice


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
