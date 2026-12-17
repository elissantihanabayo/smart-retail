from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.cache import cache
from django.conf import settings
from django.utils import timezone
from core.decorators import permission_required_attr
from core.utils import log_action
from .forms import LoginForm, UserForm, ProfileForm
from .models import User


def _client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request.POST or None)
    ip = _client_ip(request)
    lock_key = f'login_lock:{ip}'
    attempts_key = f'login_attempts:{ip}'
    if request.method == 'POST':
        if cache.get(lock_key):
            messages.error(request, 'Too many failed login attempts. Please wait 10 minutes and try again.')
            return render(request, 'accounts/login.html', {'form': form})
        if form.is_valid():
            username = form.cleaned_data['username'].strip()
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                if not user.is_active:
                    messages.error(request, 'This account is inactive.')
                else:
                    cache.delete(attempts_key)
                    cache.delete(lock_key)
                    login(request, user)
                    log_action(request, 'login', 'User', user.id, f'User {user.username} logged in from {ip}')
                    return redirect('dashboard')
            else:
                attempts = cache.get(attempts_key, 0) + 1
                cache.set(attempts_key, attempts, settings.LOGIN_LOCKOUT_SECONDS)
                remaining = max(0, settings.LOGIN_MAX_ATTEMPTS - attempts)
                if attempts >= settings.LOGIN_MAX_ATTEMPTS:
                    cache.set(lock_key, True, settings.LOGIN_LOCKOUT_SECONDS)
                    log_action(request, 'login_locked', 'User', '', f'Login lockout triggered for IP {ip} username={form.cleaned_data.get("username","")}', business=None)
                    messages.error(request, 'Too many failed login attempts. Please wait 10 minutes and try again.')
                else:
                    messages.error(request, f'Invalid username or password. {remaining} attempt(s) remaining.')
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    if request.user.is_authenticated:
        log_action(request, 'logout', 'User', request.user.id, f'User {request.user.username} logged out')
    logout(request)
    return redirect('login')


@login_required
def profile_view(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Profile updated.')
        return redirect('profile')
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def password_change_view(request):
    from django.contrib.auth.forms import PasswordChangeForm
    from django.contrib.auth import update_session_auth_hash
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        log_action(request, 'password_change', 'User', user.id, f'User {user.username} changed password')
        messages.success(request, 'Password changed successfully.')
        return redirect('profile')
    return render(request, 'accounts/password_change.html', {'form': form})


@login_required
@permission_required_attr('can_manage_users')
def users_list(request):
    q = request.GET.get('q','').strip()
    users = User.objects.filter(business=request.business).order_by('username')
    if q:
        users = users.filter(Q(username__icontains=q)|Q(first_name__icontains=q)|Q(last_name__icontains=q)|Q(email__icontains=q))
    return render(request, 'accounts/users_list.html', {'users': users, 'q': q})


@login_required
@permission_required_attr('can_manage_users')
def user_create(request):
    form = UserForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        user.business = request.business
        pwd = form.cleaned_data.get('password')
        if not pwd:
            form.add_error('password', 'Password is required for new users.')
        else:
            user.set_password(pwd)
            user.save()
            log_action(request, 'create', 'User', user.id, f'Created user {user.username} ({user.role})')
            messages.success(request, 'User created successfully.')
            return redirect('users_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Add User'})


@login_required
@permission_required_attr('can_manage_users')
def user_edit(request, pk):
    user_obj = get_object_or_404(User, pk=pk, business=request.business)
    form = UserForm(request.POST or None, instance=user_obj)
    if request.method == 'POST' and form.is_valid():
        user = form.save(commit=False)
        pwd = form.cleaned_data.get('password')
        if pwd:
            user.set_password(pwd)
        user.save()
        log_action(request, 'update', 'User', user.id, f'Updated user {user.username}')
        messages.success(request, 'User updated successfully.')
        return redirect('users_list')
    return render(request, 'accounts/user_form.html', {'form': form, 'title': 'Edit User', 'user_obj': user_obj})


@login_required
@permission_required_attr('can_manage_users')
def user_toggle(request, pk):
    user_obj = get_object_or_404(User, pk=pk, business=request.business)
    if user_obj == request.user:
        messages.error(request, 'You cannot deactivate your own account.')
        return redirect('users_list')
    user_obj.is_active = not user_obj.is_active
    user_obj.save(update_fields=['is_active'])
    log_action(request, 'toggle_active', 'User', user_obj.id, f"Set {user_obj.username} active={user_obj.is_active}")
    messages.success(request, f"User {'activated' if user_obj.is_active else 'deactivated'}.")
    return redirect('users_list')
