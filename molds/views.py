from django.shortcuts import render, redirect
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordChangeView, PasswordResetConfirmView
from .forms import RegistrationForm, LoginForm, UserPasswordResetForm, UserSetPasswordForm, UserPasswordChangeForm
from django.contrib.auth import logout
from .models import *

def default(request):
    context = {
        'parent': 'login',
        'segment': 'default'
    }
    return render(request, 'molds/login.html', context)

def dashboard_view(request):
    # 获取MoldSet中status为enough和not_enough的比例
    moldset_status_data = MoldSet.objects.values('status').annotate(count=models.Count('status'))
    
    # 获取MoldSet中status为not_enough的name和code
    not_enough_molds = MoldSet.objects.filter(status='not_enough').values('name', 'code')
    
    # 获取MoldModule中所有module_status的占比
    moldmodule_status_data = MoldModule.objects.values('module_status').annotate(count=models.Count('module_status'))
    
    context = {
        'moldset_status_data': moldset_status_data,
        'not_enough_molds': not_enough_molds,
        'moldmodule_status_data': moldmodule_status_data,
    }
    
    return render(request, 'pages/dashboards/default.html', context)

def mold_management_view(request):
    # 获取MoldSet中status为enough和not_enough的比例
    moldset_status_data = MoldSet.objects.values('status').annotate(count=models.Count('status'))
    
    # 获取MoldSet中status为not_enough的name和code
    not_enough_molds = MoldSet.objects.filter(status='not_enough').values('name', 'code')
    
    context = {
        'moldset_status_data': moldset_status_data,
        'not_enough_molds': not_enough_molds,
    }
    
    return render(request, 'pages/apps/datatables.html', context)

# Authentication -> Register
def basic_register(request):
    return handle_register(request, 'accounts/signup/basic.html', 'basic-login')

def cover_register(request):
    return handle_register(request, 'accounts/signup/cover.html', 'cover-login')

def illustration_register(request):
    return handle_register(request, 'accounts/signup/illustration.html', 'illustration-login')

def handle_register(request, template_name, redirect_name):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect(f'/accounts/login/{redirect_name}/')
    else:
        form = RegistrationForm()

    context = {'form': form}
    return render(request, template_name, context)

# Authentication -> Login
class BasicLoginView(LoginView):
    template_name = 'accounts/signin/basic.html'
    form_class = LoginForm

class CoverLoginView(LoginView):
    template_name = 'accounts/signin/cover.html'
    form_class = LoginForm

class IllustrationLoginView(LoginView):
    template_name = 'accounts/signin/illustration.html'
    form_class = LoginForm

# Authentication -> Reset
class BasicResetView(PasswordResetView):
    template_name = 'accounts/reset/basic.html'
    form_class = UserPasswordResetForm

class CoverResetView(PasswordResetView):
    template_name = 'accounts/reset/cover.html'
    form_class = UserPasswordResetForm

class IllustrationResetView(PasswordResetView):
    template_name = 'accounts/reset/illustration.html'
    form_class = UserPasswordResetForm

class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/reset-confirm/basic.html'
    form_class = UserSetPasswordForm

class UserPasswordChangeView(PasswordChangeView):
    template_name = 'accounts/change/basic.html'
    form_class = UserPasswordChangeForm

# Authentication -> Lock
def basic_lock(request):
    return render(request, 'accounts/lock/basic.html')

def cover_lock(request):
    return render(request, 'accounts/lock/cover.html')

def illustration_lock(request):
    return render(request, 'accounts/lock/illustration.html')

# Authentication -> Verification
def basic_verification(request):
    return render(request, 'accounts/verification/basic.html')

def cover_verification(request):
    return render(request, 'accounts/verification/cover.html')

def illustration_verification(request):
    return render(request, 'accounts/verification/illustration.html')

# Error Handling
def error_404(request, exception=None):
    return render(request, 'accounts/error/404.html')

def error_500(request, exception=None):
    return render(request, 'accounts/error/500.html')

def logout_view(request):
    logout(request)
    return redirect('basic_login')
