from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from mailing.models import Mailing, MailingAttempt


class Command(BaseCommand):
    help = "Запуск рассылки по ID"

    def add_arguments(self, parser):
        parser.add_argument("mailing_id", type=int, help="ID рассылки для запуска")

    def handle(self, *args, **options):
        mailing_id = options["mailing_id"]

        try:
            mailing = Mailing.objects.get(id=mailing_id)
        except Mailing.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"Рассылка с ID {mailing_id} не найдена")
            )
            return

        # Проверяем, можно ли отправлять
        now = timezone.now()
        if not (mailing.start_time <= now <= mailing.end_time):
            self.stdout.write(
                self.style.ERROR(
                    "Рассылку можно отправлять только в период между датами начала и окончания"
                )
            )
            return

        if not mailing.is_active:
            self.stdout.write(self.style.ERROR("Рассылка отключена"))
            return

        # Отправляем рассылку
        recipients = mailing.recipients.all()
        success_count = 0
        failed_count = 0

        self.stdout.write(
            f"Начинаем отправку рассылки #{mailing_id} для {recipients.count()} получателей"
        )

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
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Письмо отправлено: {recipient.email}")
                )
            except Exception as e:
                status = "failed"
                response = str(e)
                failed_count += 1
                self.stdout.write(
                    self.style.ERROR(f"✗ Ошибка отправки {recipient.email}: {e}")
                )

            # Создаем запись о попытке
            MailingAttempt.objects.create(
                status=status, server_response=response, mailing=mailing
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"\nРассылка завершена. Успешно: {success_count}, Ошибок: {failed_count}"
            )
        )
