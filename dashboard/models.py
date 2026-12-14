"""Registro de tentativas de login – usado para bloquear ataques de força bruta."""
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class LoginAttempt(models.Model):
    ip_address = models.GenericIPAddressField("IP", null=True, blank=True)
    username = models.CharField("usuário digitado", max_length=150, blank=True)
    success = models.BooleanField("sucesso", default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "tentativa de login"
        verbose_name_plural = "tentativas de login"

    @classmethod
    def window_start(cls):
        return timezone.now() - timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)

    @classmethod
    def is_locked(cls, ip: str | None) -> bool:
        """True se este IP errou a senha várias vezes nos últimos minutos."""
        recent_failures = cls.objects.filter(
            ip_address=ip, success=False, created_at__gte=cls.window_start()
        ).count()
        return recent_failures >= settings.LOGIN_MAX_ATTEMPTS

    @classmethod
    def register(cls, ip: str | None, username: str, success: bool) -> None:
        cls.objects.create(ip_address=ip, username=username[:150], success=success)
        if success:
            # Login correto: zera as falhas deste IP
            cls.objects.filter(ip_address=ip, success=False).delete()
        # Limpeza de registros antigos (mais de 30 dias)
        cls.objects.filter(created_at__lt=timezone.now() - timedelta(days=30)).delete()
