from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Accountant, Student, Payment, Invoice, InvoiceItem
import csv
import io
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
import json


def accountant_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            # Check if user is an accountant
            try:
                accountant = Accountant.objects.get(user=user)
                login(request, user)
                messages.success(request, f'Welcome back, {user.username}!')
                return redirect('accountant_dashboard')
            except Accountant.DoesNotExist:
                messages.error(request, 'You are not registered as an accountant.')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accountant_login.html')


def accountant_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        employee_id = request.POST.get('employee_id', '')
        phone = request.POST.get('phone', '')

        # Validation
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accountant_register.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'accountant_register.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'accountant_register.html')

        # Create user and accountant profile
        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            Accountant.objects.create(user=user, employee_id=employee_id, phone=phone)
            messages.success(request, 'Registration successful! Please login.')
            return redirect('accountant_login')
        except Exception as e:
            messages.error(request, f'Error creating account: {str(e)}')

    return render(request, 'accountant_register.html')


@login_required(login_url='accountant_login')
def accountant_dashboard(request):
    students = Student.objects.all()
    total_students = students.count()
    
    # Calculate totals from Payment model
    from django.db.models import Sum, F
    total_collected = Payment.objects.aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Calculate total invoiced amount
    total_invoiced = Invoice.objects.aggregate(
        total=Sum(F('items__quantity') * F('items__unit_price'))
    )['total'] or 0
    
    # Calculate outstanding balance
    total_outstanding = total_invoiced - total_collected
    
    recent_payments = Payment.objects.all().order_by('-created_at')[:5]

    context = {
        'total_students': total_students,
        'total_collected': total_collected,
        'total_outstanding': total_outstanding,
        'total_invoiced': total_invoiced,
        'recent_payments': recent_payments,
        'students': students[:10],
    }
    return render(request, 'accountant_dashboard.html', context)


@login_required(login_url='accountant_login')
def student_upload(request):
    students = Student.objects.all().order_by('-created_at')

    if request.method == 'POST':
        uploaded_file = request.FILES.get('csv_file')

        if not uploaded_file:
            messages.error(request, 'Please select a file to upload.')
            return render(request, 'students_upload.html', {'students': students})

        file_name = uploaded_file.name.lower()

        try:
            if file_name.endswith('.csv'):
                # Handle CSV file
                decoded_file = uploaded_file.read().decode('utf-8-sig')  # Handle BOM
                # Replace different newline formats
                decoded_file = decoded_file.replace('\r\n', '\n').replace('\r', '\n')
                io_string = io.StringIO(decoded_file)
                reader = csv.DictReader(io_string)

                success_count = 0
                error_count = 0

                for row in reader:
                    try:
                        # Get or create student
                        admission_number = row.get('admission_number', row.get('Admission Number', row.get('adm_no', ''))).strip()

                        if not admission_number:
                            error_count += 1
                            continue

                        student, created = Student.objects.update_or_create(
                            admission_number=admission_number,
                            defaults={
                                'first_name': row.get('first_name', row.get('First Name', '')).strip(),
                                'last_name': row.get('last_name', row.get('Last Name', '')).strip(),
                                'class_name': row.get('class_name', row.get('Class', row.get('class', ''))).strip(),
                                'stream': row.get('stream', row.get('Stream', '')).strip(),
                                'gender': row.get('gender', row.get('Gender', '')).strip(),
                                'parent_phone': row.get('parent_phone', row.get('Phone', '')).strip(),
                                'parent_email': row.get('parent_email', row.get('Email', '')).strip(),

                            }
                        )
                        success_count += 1
                    except Exception as e:
                        error_count += 1
                        continue

                messages.success(request, f'Successfully uploaded {success_count} students. {error_count} errors.')

            elif file_name.endswith(('.xls', '.xlsx')):
                # Handle Excel file
                try:
                    import openpyxl

                    wb = openpyxl.load_workbook(uploaded_file)
                    ws = wb.active

                    # Get headers from first row
                    headers = [cell.value for cell in ws[1]]

                    success_count = 0
                    error_count = 0

                    for row in ws.iter_rows(min_row=2, values_only=True):
                        try:
                            row_dict = dict(zip(headers, row))

                            admission_number = str(row_dict.get('admission_number', row_dict.get('Admission Number', row_dict.get('adm_no', ''))) or '').strip()

                            if not admission_number:
                                error_count += 1
                                continue

                            student, created = Student.objects.update_or_create(
                                admission_number=admission_number,
                                defaults={
                                    'first_name': str(row_dict.get('first_name', row_dict.get('First Name', '')) or '').strip(),
                                    'last_name': str(row_dict.get('last_name', row_dict.get('Last Name', '')) or '').strip(),
                                    'class_name': str(row_dict.get('class_name', row_dict.get('Class', row_dict.get('class', ''))) or '').strip(),
                                    'stream': str(row_dict.get('stream', row_dict.get('Stream', '')) or '').strip(),
                                    'gender': str(row_dict.get('gender', row_dict.get('Gender', '')) or '').strip(),
                                    'parent_phone': str(row_dict.get('parent_phone', row_dict.get('Phone', '')) or '').strip(),
                                    'parent_email': str(row_dict.get('parent_email', row_dict.get('Email', '')) or '').strip(),

                                }
                            )
                            success_count += 1
                        except Exception as e:
                            error_count += 1
                            continue

                    messages.success(request, f'Successfully uploaded {success_count} students. {error_count} errors.')

                except ImportError:
                    messages.error(request, 'openpyxl library is required for Excel files. Please install it: pip install openpyxl')
            else:
                messages.error(request, 'Invalid file format. Please upload a CSV or Excel file.')

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')

        return redirect('student_upload')

    return render(request, 'students_upload.html', {'students': students})


@login_required(login_url='accountant_login')
def student_list(request):
    students = Student.objects.all().order_by('admission_number')
    return render(request, 'student_list.html', {'students': students})


def accountant_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')


@login_required(login_url='accountant_login')
def invoice_list(request):
    invoices = Invoice.objects.all().order_by('-created_at')
    context = {
        'invoices': invoices
    }
    return render(request, 'invoice_list.html', context)


@login_required(login_url='accountant_login')
def invoice_create(request):
    if request.method == 'POST':
        try:
            # Get form data
            student_selection = request.POST.get('student_selection')
            due_date = request.POST.get('due_date')
            notes = request.POST.get('notes', '')
            status = request.POST.get('status', 'Draft')
            
            # Generate invoice number
            last_invoice = Invoice.objects.order_by('-id').first()
            if last_invoice:
                last_number = int(last_invoice.invoice_number.split('-')[1])
                invoice_number = f"INV-{last_number + 1:05d}"
            else:
                invoice_number = "INV-00001"
            
            # Create invoice
            invoice = Invoice.objects.create(
                invoice_number=invoice_number,
                due_date=due_date,
                status=status,
                notes=notes,
                created_by=request.user
            )
            
            # Add students
            if student_selection == 'all':
                students = Student.objects.all()
                invoice.students.set(students)
            elif student_selection == 'multiple':
                student_ids = request.POST.getlist('selected_students')
                students = Student.objects.filter(id__in=student_ids)
                invoice.students.set(students)
            else:  # single
                student_id = request.POST.get('single_student')
                student = Student.objects.get(id=student_id)
                invoice.students.add(student)
            
            # Get items data from JSON
            items_data = request.POST.get('items_data')
            if items_data:
                items = json.loads(items_data)
                for item in items:
                    InvoiceItem.objects.create(
                        invoice=invoice,
                        item_or_service=item['item_or_service'],
                        description=item.get('description', ''),
                        quantity=int(item.get('quantity', 1)),
                        unit_price=float(item['unit_price'])
                    )
            
            messages.success(request, f'Invoice {invoice_number} created successfully!')
            return redirect('invoice_detail', invoice_id=invoice.id)
            
        except Exception as e:
            messages.error(request, f'Error creating invoice: {str(e)}')
    
    students = Student.objects.all().order_by('admission_number')
    context = {
        'students': students,
        'default_due_date': (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d')
    }
    return render(request, 'invoice_create.html', context)


@login_required(login_url='accountant_login')
def invoice_detail(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)
    items = invoice.items.all()
    
    context = {
        'invoice': invoice,
        'items': items
    }
    return render(request, 'invoice_detail.html', context)


@login_required(login_url='accountant_login')
def invoice_delete(request, invoice_id):
    invoice = get_object_or_404(Invoice, id=invoice_id)
    invoice.delete()
    messages.success(request, 'Invoice deleted successfully!')
    return redirect('invoice_list')
