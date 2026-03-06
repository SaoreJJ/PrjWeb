from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from mailing.models import Client, Message, Mailing


class Command(BaseCommand):
    help = "Создание групп пользователей и назначение прав"

    def handle(self, *args, **options):
        # Создаем группу Менеджеры
        managers_group, created = Group.objects.get_or_create(name="Менеджеры")

        if created:
            self.stdout.write(self.style.SUCCESS('Группа "Менеджеры" создана'))
        else:
            self.stdout.write('Группа "Менеджеры" уже существует')

        # Получаем права для менеджеров
        content_types = {
            "client": ContentType.objects.get_for_model(Client),
            "message": ContentType.objects.get_for_model(Message),
            "mailing": ContentType.objects.get_for_model(Mailing),
        }

        permissions = [
            # Права на просмотр всех клиентов
            Permission.objects.get_or_create(
                codename="can_view_all_clients",
                name="Может просматривать всех клиентов",
                content_type=content_types["client"],
            )[0],
            # Права на просмотр всех сообщений
            Permission.objects.get_or_create(
                codename="can_view_all_messages",
                name="Может просматривать все сообщения",
                content_type=content_types["message"],
            )[0],
            # Права на просмотр всех рассылок
            Permission.objects.get_or_create(
                codename="can_view_all_mailings",
                name="Может просматривать все рассылки",
                content_type=content_types["mailing"],
            )[0],
            # Права на отключение рассылок
            Permission.objects.get_or_create(
                codename="can_disable_mailings",
                name="Может отключать рассылки",
                content_type=content_types["mailing"],
            )[0],
        ]

        # Добавляем права группе
        for perm in permissions:
            managers_group.permissions.add(perm)

        self.stdout.write(
            self.style.SUCCESS('Права успешно добавлены группе "Менеджеры"')
        )
