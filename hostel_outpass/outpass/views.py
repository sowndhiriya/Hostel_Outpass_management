from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from .forms import RegistrationForm
from .models import StudentProfile, OutpassRequest
from datetime import date, timedelta, datetime
from django.db.models import Count
from django.utils import timezone 



# ---------------- Login Page ----------------
def home_login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        role = request.POST.get('role')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            if role == 'admin':
                if user.is_staff or user.is_superuser:
                    login(request, user)
                    return redirect("admin_dashboard")
                else:
                    messages.error(request, "You are not an admin.")
            else:  # student
                try:
                    _ = user.studentprofile
                except StudentProfile.DoesNotExist:
                    messages.error(request, "No student profile found for this user.")
                else:
                    login(request, user)
                    return redirect("student_form")
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'login.html')


# ---------------- Registration Page ----------------
def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = User.objects.create(
                username=form.cleaned_data['username'],
                first_name=form.cleaned_data.get('first_name', ''),
                last_name=form.cleaned_data.get('last_name', ''),
                email=form.cleaned_data['email'],
            )
            user.set_password(form.cleaned_data['password1'])
            user.save()

            StudentProfile.objects.create(
                user=user,
                roll_number=form.cleaned_data['roll_number'],
                mobile_number=form.cleaned_data['mobile_number'],
                gender=form.cleaned_data['gender'],
                branch=form.cleaned_data['branch'],
                department=form.cleaned_data['department'],
            )
            messages.success(request, "Registration successful. You can now log in.")
            return redirect('login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = RegistrationForm()

    return render(request, 'register.html', {'form': form})


# ---------------- Student Form ----------------
@login_required
def student_form(request):
    hours = range(1, 13)
    minutes = [f"{m:02d}" for m in range(0, 60)]
    ampm = ['AM', 'PM']

    if request.method == "POST":
        branch = request.POST.get("branch")
        department = request.POST.get("department")
        reason = request.POST.get("reason")
        date_str = request.POST.get("date")

        from_hour = int(request.POST.get("from_hour"))
        from_minute = int(request.POST.get("from_minute"))
        from_ampm = request.POST.get("from_ampm")

        to_hour = int(request.POST.get("to_hour"))
        to_minute = int(request.POST.get("to_minute"))
        to_ampm = request.POST.get("to_ampm")

        if from_ampm == 'PM' and from_hour != 12:
            from_hour += 12
        elif from_ampm == 'AM' and from_hour == 12:
            from_hour = 0

        if to_ampm == 'PM' and to_hour != 12:
            to_hour += 12
        elif to_ampm == 'AM' and to_hour == 12:
            to_hour = 0

        try:
            from_time = datetime.strptime(f"{date_str} {from_hour}:{from_minute}", "%Y-%m-%d %H:%M")
            to_time = datetime.strptime(f"{date_str} {to_hour}:{to_minute}", "%Y-%m-%d %H:%M")
        except Exception:
            messages.error(request, "Invalid date/time format")
            return render(request, "student/student_form.html", {
                "hours": hours, "minutes": minutes, "ampm": ampm
            })

        try:
            student_profile = StudentProfile.objects.get(user=request.user)

            OutpassRequest.objects.create(
                student=student_profile,
                student_name=student_profile.user.get_full_name() or student_profile.user.username,
                register_number=student_profile.roll_number,
                branch=branch,
                department=department,
                reason=reason,
                from_time=from_time,
                to_time=to_time
            )
            messages.success(request, "Outpass request submitted successfully!")
            return redirect("student_status")

        except StudentProfile.DoesNotExist:
            messages.error(request, "No student profile found for this account.")

    return render(request, "student/student_form.html", {
        "hours": hours, "minutes": minutes, "ampm": ampm
    })


# ---------------- Admin Helpers ----------------
def staff_check(user):
    return user.is_staff or user.is_superuser


# ---------------- Admin Dashboard ----------------
@login_required
@user_passes_test(staff_check)
def admin_dashboard(request):
    students = StudentProfile.objects.select_related('user').all().order_by('-created_at')
    total = students.count()
    requests = OutpassRequest.objects.order_by('-created_at')

    if request.method == "POST":
        req_id = request.POST.get('request_id')
        status = request.POST.get('status')
        rejection_reason = request.POST.get('rejection_reason', '')

        outpass = OutpassRequest.objects.get(id=req_id)

        if status == 'Rejected' and not rejection_reason.strip():
            messages.error(request, "Rejection reason is required when rejecting a request.")
            return redirect('admin_dashboard')

        outpass.status = status
        outpass.rejection_reason = rejection_reason if status == 'Rejected' else ''
        outpass.save()
        messages.success(request, f"{outpass.student_name}'s request updated to {status}")
        return redirect('admin_dashboard')

    return render(request, 'admin/admin_dashboard.html', {
        'students': students, 'requests': requests, 'total': total,
    })


# ---------------- Delete Student ----------------
@login_required
@user_passes_test(staff_check)
def delete_student(request, student_id):
    if request.method == "POST":
        try:
            user = User.objects.get(id=student_id)
            student_profile = StudentProfile.objects.get(user=user)

            # Delete all related outpass requests first
            OutpassRequest.objects.filter(student=student_profile).delete()

            # Delete the student profile
            student_profile.delete()

            # Then delete the user account
            user.delete()

            messages.success(request, "Student and related records deleted successfully!")
        except (User.DoesNotExist, StudentProfile.DoesNotExist):
            messages.error(request, "Student not found.")
    return redirect('admin_dashboard')




# ---------------- Logout ----------------
def user_logout(request):
    logout(request)
    return redirect('login')


# ---------------- Student Status ----------------
@login_required
def student_status(request):
    student_profile = request.user.studentprofile
    requests = OutpassRequest.objects.filter(student=student_profile).order_by('-from_time')
    return render(request, 'student/student_status.html', {'requests': requests})


# ---------------- Admin Requests ----------------
@login_required
@user_passes_test(staff_check)
def admin_requests(request):
    # ✅ Fetch all requests in submission order (oldest first)
    requests = OutpassRequest.objects.all().order_by('id')  

    if request.method == 'POST':
        req_id = request.POST.get('request_id')
        status = request.POST.get('status', '').strip()
        rejection_reason = request.POST.get('rejection_reason', '').strip()

        if not status:
            messages.error(request, "Status is required.")
            return redirect('admin_requests')

        outpass = get_object_or_404(OutpassRequest, id=req_id)

        if status == 'Rejected' and not rejection_reason and not outpass.reason_for_rejection:
            messages.error(request, "Rejection reason is required when rejecting a request.")
            return redirect('admin_requests')

        outpass.status = status
        if status == 'Rejected' and rejection_reason:
            outpass.reason_for_rejection = rejection_reason
        elif status != 'Rejected':
            outpass.reason_for_rejection = ''

        outpass.save()
        messages.success(request, f"Request updated to {status}")
        return redirect('admin_requests')

    return render(request, 'admin/student_requests.html', {'requests': requests})



# ---------------- Update Request Status ----------------
@login_required
@user_passes_test(staff_check)
def update_request_status(request, request_id, status):
    req = get_object_or_404(OutpassRequest, id=request_id)
    req.status = status
    if status == "Rejected":
        rejection_reason = request.POST.get("rejection_reason", "").strip()
        if not rejection_reason:
            messages.error(request, "Rejection reason is required when rejecting a request.")
            return redirect('admin_requests')
        req.rejection_reason = rejection_reason
    else:
        req.rejection_reason = ""
    req.save()
    messages.success(request, f"Request status updated to {status}")
    return redirect('admin_requests')


# ---------------- Stats View ----------------
@login_required
@user_passes_test(staff_check)
def stats_view(request):
    # Get filter from query params: day, week, month, year
    filter_by = request.GET.get('filter', 'all')  # default show all

    now = timezone.now()
    requests = OutpassRequest.objects.all()

    if filter_by == 'day':
        start_date = now - timedelta(days=1)
        requests = requests.filter(from_time__gte=start_date)
    elif filter_by == 'week':
        start_date = now - timedelta(weeks=1)
        requests = requests.filter(from_time__gte=start_date)
    elif filter_by == 'month':
        start_date = now - timedelta(days=30)
        requests = requests.filter(from_time__gte=start_date)
    elif filter_by == 'year':
        start_date = now - timedelta(days=365)
        requests = requests.filter(from_time__gte=start_date)

    total_count = requests.count()
    approved_count = requests.filter(status='Approved').count()
    rejected_count = requests.filter(status='Rejected').count()
    pending_count = requests.filter(status='Pending').count()

    context = {
        'requests': requests,
        'total_count': total_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'pending_count': pending_count,
        'filter_by': filter_by
    }
    return render(request, 'admin/stats.html', context)