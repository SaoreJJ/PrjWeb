from django.views.generic import CreateView, DetailView, UpdateView
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.views import View
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from .forms import UserRegistrationForm, UserProfileForm
from .models import User, EmailVerificationToken


class UserRegistrationView(CreateView):
    model = User
    form_class = UserRegistrationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.object

        # Создаем токен для подтверждения
        token = EmailVerificationToken.objects.create(user=user)

        # Отправляем письмо
        verification_url = self.request.build_absolute_uri(
            reverse('users:verify_email', kwargs={'token': token.token})
        )

        send_mail(
            subject='Подтверждение регистрации',
            message=f'Для подтверждения регистрации перейдите по ссылке: {verification_url}',
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[user.email],
            fail_silently=False,
        )

        messages.success(self.request, 'На ваш email отправлена ссылка для подтверждения регистрации.')
        return response


class VerifyEmailView(View):
    def get(self, request, token):
        verification_token = get_object_or_404(EmailVerificationToken, token=token)

        if verification_token.is_valid():
            user = verification_token.user
            user.is_active = True
            user.email_verified = True
            user.save()
            verification_token.delete()
            messages.success(request, 'Email успешно подтвержден! Теперь вы можете войти.')
        else:
            messages.error(request, 'Ссылка для подтверждения устарела. Запросите новую.')

        return redirect('users:login')


class UserLoginView(LoginView):
    template_name = "users/login.html"


class UserLogoutView(LogoutView):
    pass


class ProfileView(LoginRequiredMixin, DetailView):
    model = User
    template_name = "users/profile.html"
    context_object_name = "profile_user"

    def get_object(self):
        return self.request.user


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserProfileForm
    template_name = "users/profile_edit.html"
    success_url = reverse_lazy("users:profile")

    def get_object(self):
        return self.request.user