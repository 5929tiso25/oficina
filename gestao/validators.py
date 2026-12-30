import re

from django.core.exceptions import ValidationError
from django.utils import timezone

FORMATOS_MATRICULA = re.compile(
    r"^(\d{2}-\d{2}-[A-Z]{2}|\d{2}-[A-Z]{2}-\d{2}|[A-Z]{2}-\d{2}-\d{2}|[A-Z]{2}-\d{2}-[A-Z]{2})$"
)


def validar_nif(valor):
    """Confirma os 9 dígitos e o dígito de controlo (módulo 11)."""
    if not re.fullmatch(r"[0-9]{9}", valor):
        raise ValidationError("O NIF deve ter exatamente 9 dígitos.")
    soma = sum(int(digito) * peso for digito, peso in zip(valor[:8], range(9, 1, -1)))
    resto = soma % 11
    controlo = 0 if resto < 2 else 11 - resto
    if controlo != int(valor[8]):
        raise ValidationError("O NIF não é válido.")


def validar_telefone(valor):
    if not re.fullmatch(r"\+?[0-9]{9,15}", valor):
        raise ValidationError("Indique um telefone com 9 a 15 dígitos, sem espaços.")


def validar_matricula(valor):
    if not FORMATOS_MATRICULA.fullmatch(valor):
        raise ValidationError("Use um formato português, por exemplo AA-00-BB.")


def validar_ano(valor):
    maximo = timezone.localdate().year + 1
    if not 1900 <= valor <= maximo:
        raise ValidationError(f"O ano deve estar entre 1900 e {maximo}.")
