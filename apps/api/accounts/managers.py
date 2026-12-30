from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """Manager del usuario por email (Sprint 1, Fase 3 multiusuario).

    La normalización baja **todo** el email a minúsculas (no solo el dominio,
    como hace el `normalize_email` genérico): la unicidad insensible a
    mayúsculas también la garantiza en PostgreSQL la constraint
    `Lower("email")` del modelo.
    """

    use_in_migrations = True

    def normalize_email(self, email):
        email = (email or "").strip()
        return super().normalize_email(email).lower() if email else email

    def _create_user(self, email, password, **extra_fields):
        if not email or not email.strip():
            raise ValueError("El usuario debe tener un email.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)
