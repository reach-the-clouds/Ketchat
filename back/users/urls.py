from django.urls import path
from .views import (
    RegisterView, LoginView, FaceLoginView, UserInfoView, LogoutView, 
    UserProfileView, ChangePasswordView, UpdateContactView,
    SearchUsersView, RecommendUsersView, UploadAvatarView,
    UserProfileByIdView, GetAvatarView, DeleteAccountView, PrivacySettingsView,
    SendVerificationCodeView, VerifyCodeView
)

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('face-login/', FaceLoginView.as_view(), name='face-login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('me/', UserInfoView.as_view(), name='user-info'),
    path('profile/', UserProfileView.as_view(), name='user-profile'),
    path('<int:user_id>/profile/', UserProfileByIdView.as_view(), name='user-profile-by-id'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('update-contact/', UpdateContactView.as_view(), name='update-contact'),
    path('delete-account/', DeleteAccountView.as_view(), name='delete-account'),
    path('search/', SearchUsersView.as_view(), name='search-users'),
    path('recommendations/', RecommendUsersView.as_view(), name='recommend-users'),
    path('upload-avatar/', UploadAvatarView.as_view(), name='upload-avatar'),
    path('avatar/<int:storage_id>/', GetAvatarView.as_view(), name='get-avatar'),
    path('privacy-settings/', PrivacySettingsView.as_view(), name='privacy-settings'),
    path('send-code/', SendVerificationCodeView.as_view(), name='send-code'),
    path('verify-code/', VerifyCodeView.as_view(), name='verify-code'),
]
