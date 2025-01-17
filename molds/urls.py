from django.urls import path
from . import views
from . import table_views
from users import views as user_views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.default, name="index"),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('mold_management/', table_views.table_datatables, name='mold_management'),
    path('mold_management/view_module/<str:module_code>/', views.view_module, name='view_module'),
    path('check-need-refresh/<int:mold_set_id>/', views.check_need_refresh, name='check_need_refresh'),
    path('create-moldset/', views.create_moldset, name='create_moldset'),
    path('employee-operations/', views.employee_operations, name='employee_operations'),
    path('inbound-operation/', views.inbound_operation, name='inbound_operation'),
    path('outbound-operation/', views.outbound_operation, name='outbound_operation'),
    path('confirm-outbound/<int:operation_id>/', views.confirm_outbound, name='confirm_outbound'),
    path('cancel-outbound/<int:operation_id>/', views.cancel_outbound, name='cancel_outbound'),
    path('damage-report-operation/', views.damage_report_operation, name='damage_report_operation'),
    path('repair-inbound/<str:module_unique_code>/', views.repair_inbound, name='repair_inbound'),
    path('scrap-module/<str:module_unique_code>/', views.scrap_module, name='scrap_module'),  # 新增路径
    path('employee-operations/get-modules/<str:mold_set_code>/all/', views.get_damage_modules, name='get_damage_modules'),
    path('employee-operations/get-inbound-modules/<str:mold_set_code>/', views.get_inbound_modules, name='get_inbound_modules'),
    path('employee-operations/get-outbound-modules/<str:mold_set_code>/', views.get_outbound_modules, name='get_outbound_modules'),

    path('moldset-codes/', views.get_moldset_codes, name='get_moldset_codes'),

    path('test_module_pass/<int:module_id>/', views.test_module_pass, name='test_module_pass'),
    path('test_module_fail/<int:module_id>/', views.test_module_fail, name='test_module_fail'),
    # Authentication -> Register
    path('register/basic-register/', views.basic_register, name="basic_register"),
    path('register/cover-register/', views.cover_register, name="cover_register"),
    path('register/illustration-register/', views.illustration_register, name="illustration_register"),
    # Authentication -> Login
    path('login/basic-login/', views.BasicLoginView.as_view(), name="basic_login"),
    path('login/cover-login/', views.CoverLoginView.as_view(), name="cover_login"),
    path('login/illustration-login/', views.IllustrationLoginView.as_view(), name="illustration_login"),
    # Authentication -> Reset
    path('reset/basic-reset/', views.BasicResetView.as_view(), name="basic_reset"),
    path('reset/cover-reset/', views.CoverResetView.as_view(), name="cover_reset"),
    path('reset/illustration-reset/', views.IllustrationResetView.as_view(), name="illustration_reset"),

    path('password-change/', views.UserPasswordChangeView.as_view(), name='password_change'),
    path('password-change-done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='accounts/done/change-done.html'
    ), name="password_change_done"),
    path('password-reset-done/', auth_views.PasswordResetDoneView.as_view(
        template_name='accounts/done/basic.html'
    ), name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
        views.UserPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset-complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='accounts/complete/basic.html'
    ), name='password_reset_complete'),

    # Authentication -> Lock
    path('lock/basic-lock/', views.basic_lock, name="basic_lock"),
    path('lock/cover-lock/', views.cover_lock, name="cover_lock"),
    path('lock/illustration-lock/', views.illustration_lock, name='illustration_lock'),
    # Authentication -> Verification
    path('verification/basic-verification/', views.basic_verification, name="basic_verification"),
    path('verification/cover-verification/', views.cover_verification, name="cover_verification"),
    path('verification/illustration-verification/', views.illustration_verification, name="illustration_verification"),
    path('logout/', views.logout_view, name="logout"),
]
