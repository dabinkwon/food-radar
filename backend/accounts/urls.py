from django.urls import path

from . import views


app_name = 'accounts'

urlpatterns = [
    path('registration/', views.AccountRegisterView.as_view(), name='registration'),
    path('login/', views.AccountLoginView.as_view(), name='login'),
    path('logout/', views.AccountLogoutView.as_view(), name='logout'),
    path('user/', views.ProfileView.as_view(), name='profile'),
]
