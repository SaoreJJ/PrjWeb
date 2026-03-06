from django.urls import reverse_lazy
from django.views.generic import (
    ListView,
    DetailView,
    CreateView,
    UpdateView,
    DeleteView,
    View,
)
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from .models import Client, Message, Mailing, MailingAttempt
from .forms import ClientForm, MessageForm, MailingForm
from django.views.decorators.cache import cache_page
from django.utils.decorators import method_decorator


class OwnerRequiredMixin(UserPassesTestMixin):
    """Миксин для проверки владельца объекта"""

    def test_func(self):
        obj = self.get_object()
        return obj.owner == self.request.user or self.request.user.is_superuser


class ClientListView(LoginRequiredMixin, ListView):
    model = Client
    template_name = "mailing/client_list.html"
    context_object_name = "clients"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_clients"):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientDetailView(LoginRequiredMixin, DetailView):
    model = Client
    template_name = "mailing/client_detail.html"
    context_object_name = "client"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_clients"):
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class ClientCreateView(LoginRequiredMixin, CreateView):
    model = Client
    form_class = ClientForm
    template_name = "mailing/client_form.html"
    success_url = reverse_lazy("mailing:client_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Client
    form_class = ClientForm
    template_name = "mailing/client_form.html"
    success_url = reverse_lazy("mailing:client_list")


class ClientDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Client
    template_name = "mailing/client_confirm_delete.html"
    success_url = reverse_lazy("mailing:client_list")


class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = "mailing/message_list.html"
    context_object_name = "messages"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_messages"):
            return Message.objects.all()
        return Message.objects.filter(owner=self.request.user)


class MessageDetailView(LoginRequiredMixin, DetailView):
    model = Message
    template_name = "mailing/message_detail.html"
    context_object_name = "message"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_messages"):
            return Message.objects.all()
        return Message.objects.filter(owner=self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "mailing/message_form.html"
    success_url = reverse_lazy("mailing:message_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "mailing/message_form.html"
    success_url = reverse_lazy("mailing:message_list")


class MessageDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Message
    template_name = "mailing/message_confirm_delete.html"
    success_url = reverse_lazy("mailing:message_list")


class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = "mailing/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_mailings"):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Добавляем статусы для каждой рассылки
        for mailing in context["mailings"]:
            mailing.current_status = mailing.get_status()
        return context


class MailingDetailView(LoginRequiredMixin, DetailView):
    model = Mailing
    template_name = "mailing/mailing_detail.html"
    context_object_name = "mailing"

    def get_queryset(self):
        if self.request.user.has_perm("mailing.can_view_all_mailings"):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        mailing = self.get_object()
        context["current_status"] = mailing.get_status()
        context["attempts"] = MailingAttempt.objects.filter(mailing=mailing).order_by(
            "-attempt_time"
        )
        context["success_count"] = mailing.attempts.filter(status="success").count()
        context["failed_count"] = mailing.attempts.filter(status="failed").count()
        return context


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailing/mailing_form.html"
    success_url = reverse_lazy("mailing:mailing_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailing/mailing_form.html"
    success_url = reverse_lazy("mailing:mailing_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class MailingDeleteView(LoginRequiredMixin, OwnerRequiredMixin, DeleteView):
    model = Mailing
    template_name = "mailing/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingAttemptListView(LoginRequiredMixin, ListView):
    model = MailingAttempt
    template_name = "mailing/attempt_list.html"
    context_object_name = "attempts"

    def get_queryset(self):
        # Показываем только попытки рассылок пользователя
        user_mailings = Mailing.objects.filter(owner=self.request.user)
        return MailingAttempt.objects.filter(mailing__in=user_mailings).order_by(
            "-attempt_time"
        )


class MailingSendView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self):
        mailing = get_object_or_404(Mailing, pk=self.kwargs["pk"])
        return mailing.owner == self.request.user or self.request.user.has_perm(
            "mailing.can_disable_mailings"
        )

    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)

        # Проверяем, можно ли отправлять
        now = timezone.now()
        if not (mailing.start_time <= now <= mailing.end_time):
            messages.error(
                request,
                "Рассылку можно отправлять только в период между датами начала и окончания",
            )
            return redirect("mailing:mailing_detail", pk=pk)

        if not mailing.is_active:
            messages.error(request, "Рассылка отключена")
            return redirect("mailing:mailing_detail", pk=pk)

        # Отправляем рассылку
        recipients = mailing.recipients.all()
        success_count = 0
        failed_count = 0

        for recipient in recipients:
            try:
                send_mail(
                    subject=mailing.message.subject,
                    message=mailing.message.body,
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[recipient.email],
                    fail_silently=False,
                )
                status = "success"
                response = "Письмо успешно отправлено"
                success_count += 1
            except Exception as e:
                status = "failed"
                response = str(e)
                failed_count += 1

            # Создаем запись о попытке
            MailingAttempt.objects.create(
                status=status, server_response=response, mailing=mailing
            )

        messages.success(
            request,
            f"Рассылка завершена. Успешно: {success_count}, Ошибок: {failed_count}",
        )
        return redirect("mailing:mailing_detail", pk=pk)


class MailingToggleActiveView(LoginRequiredMixin, UserPassesTestMixin, View):
    def test_func(self):
        mailing = get_object_or_404(Mailing, pk=self.kwargs["pk"])
        return self.request.user.has_perm("mailing.can_disable_mailings")

    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)
        mailing.is_active = not mailing.is_active
        mailing.save()
        status = "активирована" if mailing.is_active else "деактивирована"
        messages.success(request, f"Рассылка успешно {status}")
        return redirect("mailing:mailing_detail", pk=pk)


@method_decorator(cache_page(60 * 15), name="dispatch")
class HomeView(ListView):
    model = Mailing
    template_name = "mailing/home.html"
    context_object_name = "recent_mailings"

    def get_queryset(self):
        if self.request.user.is_authenticated:
            if self.request.user.has_perm("mailing.can_view_all_mailings"):
                return Mailing.objects.all().order_by("-start_time")[:5]
            return Mailing.objects.filter(owner=self.request.user).order_by(
                "-start_time"
            )[:5]
        return Mailing.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.user.is_authenticated:
            if self.request.user.has_perm("mailing.can_view_all_mailings"):
                context["total_mailings"] = Mailing.objects.count()
                context["active_mailings"] = Mailing.objects.filter(
                    start_time__lte=timezone.now(), end_time__gte=timezone.now()
                ).count()
                context["total_clients"] = Client.objects.count()
            else:
                context["total_mailings"] = Mailing.objects.filter(
                    owner=self.request.user
                ).count()
                context["active_mailings"] = Mailing.objects.filter(
                    owner=self.request.user,
                    start_time__lte=timezone.now(),
                    end_time__gte=timezone.now(),
                ).count()
                context["total_clients"] = Client.objects.filter(
                    owner=self.request.user
                ).count()
        else:
            context["total_mailings"] = 0
            context["active_mailings"] = 0
            context["total_clients"] = 0

        return context
