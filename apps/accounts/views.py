from .forms import SignupForm
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import PasswordChangeView
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from django.db import transaction
from .models import User, UserProfile, UserRole, RolePermission, ERPModule, LoginHistory, UserSession
from .forms import LoginForm, SignupForm, UserCreateForm, UserEditForm, UserProfileForm, RoleForm
from .services import AuthService

class LoginView(View):
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboards:main_dashboard')
        form = LoginForm()
        return render(request, self.template_name, {'form': form})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user, error_msg = AuthService.authenticate_user(request, username, password)
            if user:
                messages.success(request, f"Welcome back, {user.get_full_name() or user.username}!")
                next_url = request.GET.get('next') or request.POST.get('next') or 'dashboards:main_dashboard'
                return redirect(next_url)
            messages.error(request, error_msg or "Invalid username or password.")
        return render(request, self.template_name, {'form': form})

class SignupView(View):
    template_name = 'accounts/signup.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboards:main_dashboard')
        return render(request, self.template_name, {'form': SignupForm()})

    def post(self, request):
        form = SignupForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                UserProfile.objects.get_or_create(user=user)
            authenticated_user, error_msg = AuthService.authenticate_user(
                request, user.username, form.cleaned_data['password1']
            )
            if authenticated_user:
                messages.success(request, f"Welcome to Nexus ERP, {user.get_full_name() or user.username}!")
                return redirect('dashboards:main_dashboard')
            messages.error(request, error_msg or 'Your account was created. Please sign in.')
            return redirect('accounts:login')
        return render(request, self.template_name, {'form': form})

class LogoutView(View):
    def get(self, request):
        AuthService.logout_user(request)
        messages.info(request, "You have been successfully logged out.")
        return redirect('accounts:login')

    def post(self, request):
        return self.get(request)

class ProfileView(LoginRequiredMixin, View):
    template_name = 'accounts/profile.html'

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        user_form = UserEditForm(instance=request.user)
        profile_form = UserProfileForm(instance=profile)
        login_history = LoginHistory.objects.filter(user=request.user)[:10]
        sessions = UserSession.objects.filter(user=request.user, is_active=True)
        return render(request, self.template_name, {
            'user_form': user_form,
            'profile_form': profile_form,
            'profile': profile,
            'login_history': login_history,
            'active_sessions': sessions,
        })

    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        user_form = UserEditForm(request.POST, instance=request.user)
        profile_form = UserProfileForm(request.POST, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Your profile has been updated successfully.")
            return redirect('accounts:profile')

        login_history = LoginHistory.objects.filter(user=request.user)[:10]
        sessions = UserSession.objects.filter(user=request.user, is_active=True)
        return render(request, self.template_name, {
            'user_form': user_form,
            'profile_form': profile_form,
            'profile': profile,
            'login_history': login_history,
            'active_sessions': sessions,
        })

class UserListView(LoginRequiredMixin, ListView):
    model = User
    template_name = 'accounts/user_list.html'
    context_object_name = 'users'
    paginate_by = 20

    def get_queryset(self):
        qs = User.objects.select_related('role', 'profile').all().order_by('-date_joined')
        q = self.request.GET.get('q')
        role = self.request.GET.get('role')
        status = self.request.GET.get('status')

        if q:
            qs = qs.filter(
                Q(username__icontains=q) |
                Q(email__icontains=q) |
                Q(first_name__icontains=q) |
                Q(last_name__icontains=q) |
                Q(job_title__icontains=q)
            )
        if role:
            qs = qs.filter(role__code=role)
        if status:
            is_active = status == 'active'
            qs = qs.filter(is_active=is_active)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['roles'] = UserRole.objects.filter(is_active=True)
        ctx['total_users'] = User.objects.count()
        ctx['active_users'] = User.objects.filter(is_active=True).count()
        return ctx

class UserCreateView(LoginRequiredMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        messages.success(self.request, "User created successfully.")
        return super().form_valid(form)

class UserUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserEditForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        messages.success(self.request, "User updated successfully.")
        return super().form_valid(form)

class RoleListView(LoginRequiredMixin, ListView):
    model = UserRole
    template_name = 'accounts/role_list.html'
    context_object_name = 'roles'

    def get_queryset(self):
        return UserRole.objects.prefetch_related('permissions').all()

class RoleEditView(LoginRequiredMixin, View):
    template_name = 'accounts/role_form.html'

    def get(self, request, pk=None):
        role = get_object_or_404(UserRole, pk=pk) if pk else None
        form = RoleForm(instance=role)
        modules = ERPModule.choices
        perms = {}
        if role:
            for p in role.permissions.all():
                perms[p.module] = p
        return render(request, self.template_name, {
            'form': form,
            'role': role,
            'modules': modules,
            'role_perms': perms,
        })

    def post(self, request, pk=None):
        role = get_object_or_404(UserRole, pk=pk) if pk else None
        form = RoleForm(request.POST, instance=role)

        if form.is_valid():
            role = form.save()
            # Update permissions
            for module_code, module_name in ERPModule.choices:
                can_view = request.POST.get(f'perm_{module_code}_view') == 'on'
                can_create = request.POST.get(f'perm_{module_code}_create') == 'on'
                can_edit = request.POST.get(f'perm_{module_code}_edit') == 'on'
                can_delete = request.POST.get(f'perm_{module_code}_delete') == 'on'
                can_approve = request.POST.get(f'perm_{module_code}_approve') == 'on'
                can_export = request.POST.get(f'perm_{module_code}_export') == 'on'

                RolePermission.objects.update_or_create(
                    role=role,
                    module=module_code,
                    defaults={
                        'can_view': can_view,
                        'can_create': can_create,
                        'can_edit': can_edit,
                        'can_delete': can_delete,
                        'can_approve': can_approve,
                        'can_export': can_export,
                    }
                )
            messages.success(request, f"Role '{role.name}' and permissions updated successfully.")
            return redirect('accounts:role_list')

        modules = ERPModule.choices
        return render(request, self.template_name, {'form': form, 'role': role, 'modules': modules})

class LoginHistoryListView(LoginRequiredMixin, ListView):
    model = LoginHistory
    template_name = 'accounts/login_history.html'
    context_object_name = 'logs'
    paginate_by = 30

    def get_queryset(self):
        qs = LoginHistory.objects.select_related('user').all().order_by('-created_at')
        q = self.request.GET.get('q')
        status = self.request.GET.get('status')
        if q:
            qs = qs.filter(Q(username_attempted__icontains=q) | Q(ip_address__icontains=q))
        if status:
            if status == 'success':
                qs = qs.filter(is_successful=True)
            elif status == 'failed':
                qs = qs.filter(is_successful=False)
        return qs
