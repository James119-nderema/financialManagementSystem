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
    
    # Calculate outstanding balance from all students
    total_outstanding = sum(student.balance for student in students)
    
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
    if request.method == 'POST':
        uploaded_file = request.FILES.get('csv_file')

        if not uploaded_file:
            messages.error(request, 'Please select a file to upload.')
            return redirect('student_list')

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

        return redirect('student_list')

    # If GET request, redirect to student_list
    return redirect('student_list')


@login_required(login_url='accountant_login')
def student_list(request):
    students = Student.objects.all().order_by('admission_number')
    return render(request, 'student_list.html', {'students': students})


@login_required(login_url='accountant_login')
def student_create(request):
    if request.method == 'POST':
        try:
            admission_number = request.POST.get('admission_number')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            class_name = request.POST.get('class_name')
            stream = request.POST.get('stream', '')
            gender = request.POST.get('gender', '')
            parent_phone = request.POST.get('parent_phone', '')
            parent_email = request.POST.get('parent_email', '')
            # Note: total_fees is now calculated from invoices, not stored directly
            
            # Check if admission number already exists
            if Student.objects.filter(admission_number=admission_number).exists():
                messages.error(request, f'Student with admission number {admission_number} already exists.')
                return redirect('student_list')
            
            # Create student
            student = Student.objects.create(
                admission_number=admission_number,
                first_name=first_name,
                last_name=last_name,
                class_name=class_name,
                stream=stream,
                gender=gender,
                parent_phone=parent_phone,
                parent_email=parent_email
            )
            
            messages.success(request, f'Student {first_name} {last_name} added successfully!')
            return redirect('student_list')
            
        except Exception as e:
            messages.error(request, f'Error adding student: {str(e)}')
            return redirect('student_list')
    
    return redirect('student_list')


@login_required(login_url='accountant_login')
def student_update(request, student_id):
    if request.method == 'POST':
        try:
            student = get_object_or_404(Student, id=student_id)
            
            # Get updated data
            admission_number = request.POST.get('admission_number')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            class_name = request.POST.get('class_name')
            stream = request.POST.get('stream', '')
            gender = request.POST.get('gender', '')
            parent_phone = request.POST.get('parent_phone', '')
            parent_email = request.POST.get('parent_email', '')
            # Note: total_fees is calculated from invoices, not stored directly
            
            # Check if admission number is being changed and if it already exists
            if admission_number != student.admission_number:
                if Student.objects.filter(admission_number=admission_number).exists():
                    messages.error(request, f'Admission number {admission_number} already exists.')
                    return redirect('student_list')
            
            # Update student
            student.admission_number = admission_number
            student.first_name = first_name
            student.last_name = last_name
            student.class_name = class_name
            student.stream = stream
            student.gender = gender
            student.parent_phone = parent_phone
            student.parent_email = parent_email
            
            student.save()
            
            messages.success(request, f'Student {first_name} {last_name} updated successfully!')
            return redirect('student_list')
            
        except Exception as e:
            messages.error(request, f'Error updating student: {str(e)}')
            return redirect('student_list')
    
    return redirect('student_list')


@login_required(login_url='accountant_login')
def student_delete(request, student_id):
    if request.method == 'POST':
        try:
            student = get_object_or_404(Student, id=student_id)
            student_name = f'{student.first_name} {student.last_name}'
            student.delete()
            
            messages.success(request, f'Student {student_name} deleted successfully!')
            return redirect('student_list')
            
        except Exception as e:
            messages.error(request, f'Error deleting student: {str(e)}')
            return redirect('student_list')
    
    return redirect('student_list')


@login_required(login_url='accountant_login')
def reports(request):
    from django.db.models import Sum, Count, Q
    
    # Get all students and payments
    students = Student.objects.all()
    payments = Payment.objects.all()
    
    # Basic statistics
    total_students = students.count()
    total_payments = payments.count()
    
    # Financial summary - calculate from properties since these are not DB fields
    total_collected = float(payments.aggregate(Sum('amount'))['amount__sum'] or 0)
    
    # Calculate total expected and outstanding by iterating through students
    total_expected = float(sum(student.total_fees for student in students))
    total_outstanding = float(sum(student.balance for student in students))
    
    # Collection rate
    collection_rate = (total_collected / total_expected * 100) if total_expected > 0 else 0
    
    # Calculate collection rate for circular progress (SVG circle)
    # Circle circumference = 2 * π * radius = 2 * 3.14159 * 80 = 502.65
    circumference = 502.65
    collection_rate_dash = f"{circumference * collection_rate / 100} {circumference}"
    
    # Payment methods breakdown
    payment_methods = payments.values('payment_method').annotate(
        count=Count('id'),
        total=Sum('amount')
    ).order_by('-total')
    
    # Calculate percentages for payment methods
    for method in payment_methods:
        method['total'] = float(method['total'] or 0)
        method['percentage'] = (method['total'] / total_collected * 100) if total_collected > 0 else 0
    
    # Class-wise analysis - group students by class and calculate totals
    from collections import defaultdict
    class_data = defaultdict(lambda: {
        'student_count': 0,
        'total_fees': 0,
        'fees_paid': 0,
        'balance': 0
    })
    
    for student in students:
        class_name = student.class_name
        class_data[class_name]['student_count'] += 1
        class_data[class_name]['total_fees'] += float(student.total_fees)
        class_data[class_name]['fees_paid'] += float(student.fees_paid)
        class_data[class_name]['balance'] += float(student.balance)
    
    # Convert to list and calculate collection rate per class
    class_analysis = []
    for class_name, data in sorted(class_data.items()):
        if data['total_fees'] > 0:
            data['collection_rate'] = (data['fees_paid'] / data['total_fees'] * 100)
        else:
            data['collection_rate'] = 0
        data['class_name'] = class_name
        class_analysis.append(data)
    
    # Recent payments
    recent_payments = payments.select_related('student').order_by('-created_at')[:10]
    
    context = {
        'total_students': total_students,
        'total_payments': total_payments,
        'total_collected': total_collected,
        'total_expected': total_expected,
        'total_outstanding': total_outstanding,
        'collection_rate': collection_rate,
        'collection_rate_dash': collection_rate_dash,
        'payment_methods': payment_methods,
        'class_analysis': class_analysis,
        'recent_payments': recent_payments,
    }
    
    return render(request, 'reports.html', context)


@login_required(login_url='accountant_login')
def payment_list(request):
    payments = Payment.objects.all().order_by('-created_at').select_related('student', 'recorded_by')
    
    # Calculate summary statistics
    from django.db.models import Sum, Count
    total_payments = payments.aggregate(
        total_amount=Sum('amount'),
        total_count=Count('id')
    )
    
    context = {
        'payments': payments,
        'total_amount': total_payments['total_amount'] or 0,
        'total_count': total_payments['total_count'] or 0,
    }
    return render(request, 'payment_list.html', context)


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
