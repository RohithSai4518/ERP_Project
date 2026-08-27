from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, Role, UserRole, RolePermission, LoginHistory, UserSession

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile Details'

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'job_title', 'department_name', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('ERP Details', {'fields': ('role', 'phone_number', 'job_title', 'department_name', 'theme_preference')}),
        ('Security & Session', {'fields': ('last_login_ip', 'last_activity', 'is_locked', 'locked_until')}),
    )

class RolePermissionInline(admin.TabularInline):
    model = RolePermission
    extra = 0

@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_system', 'is_active', 'created_at')
    inlines = [RolePermissionInline]

@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = ('username_attempted', 'user', 'ip_address', 'is_successful', 'failure_reason', 'created_at')
    list_filter = ('is_successful', 'created_at')
    search_fields = ('username_attempted', 'ip_address')
    readonly_fields = ('user', 'username_attempted', 'ip_address', 'user_agent', 'is_successful', 'failure_reason', 'created_at')

@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'last_activity', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('user__username', 'ip_address')
