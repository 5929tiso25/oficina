from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.urls import reverse
from django.utils import timezone

from .validators import validar_ano, validar_matricula, validar_nif, validar_telefone


class Cliente(models.Model):
    nome = models.CharField(max_length=120)
    nif = models.CharField("NIF", max_length=9, unique=True, validators=[validar_nif])
    telefone = models.CharField(max_length=16, validators=[validar_telefone])
    email = models.EmailField("e-mail", blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def get_absolute_url(self):
        return reverse("cliente_detalhe", args=[self.pk])


class Veiculo(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="veiculos")
    matricula = models.CharField(
        "matrícula", max_length=8, unique=True, validators=[validar_matricula]
    )
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    ano = models.PositiveSmallIntegerField(validators=[validar_ano])
    quilometros = models.PositiveIntegerField("quilómetros", default=0)

    class Meta:
        ordering = ["matricula"]
        verbose_name = "veículo"

    def __str__(self):
        return f"{self.matricula} ({self.marca} {self.modelo})"

    def get_absolute_url(self):
        return reverse("veiculo_detalhe", args=[self.pk])


class Servico(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField("descrição", blank=True)
    preco = models.DecimalField(
        "preço (€)", max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "serviço"
        constraints = [
            models.CheckConstraint(condition=Q(preco__gte=0), name="servico_preco_nao_negativo"),
        ]

    def __str__(self):
        return f"{self.nome} ({self.preco} €)"

    def get_absolute_url(self):
        return reverse("servico_detalhe", args=[self.pk])


class OrdemReparacao(models.Model):
    class Estado(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        EM_CURSO = "em_curso", "Em curso"
        CONCLUIDA = "concluida", "Concluída"
        CANCELADA = "cancelada", "Cancelada"

    ESTADOS_ABERTOS = [Estado.PENDENTE, Estado.EM_CURSO]

    veiculo = models.ForeignKey(
        Veiculo, on_delete=models.PROTECT, related_name="ordens", verbose_name="veículo"
    )
    servicos = models.ManyToManyField(
        Servico, through="ServicoOrdem", related_name="ordens", verbose_name="serviços"
    )
    problema = models.TextField("problema relatado")
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PENDENTE)
    data_entrada = models.DateField("data de entrada", default=timezone.localdate)
    data_prevista = models.DateField("data prevista")
    data_conclusao = models.DateField("data de conclusão", null=True, blank=True)
    custo_pecas = models.DecimalField(
        "custo das peças (€)",
        max_digits=8,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        ordering = ["-data_entrada", "-pk"]
        verbose_name = "ordem de reparação"
        verbose_name_plural = "ordens de reparação"
        constraints = [
            models.CheckConstraint(
                condition=Q(custo_pecas__gte=0), name="ordem_custo_pecas_nao_negativo"
            ),
            models.CheckConstraint(
                condition=Q(data_prevista__gte=F("data_entrada")),
                name="ordem_prevista_apos_entrada",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        estado="concluida",
                        data_conclusao__isnull=False,
                        data_conclusao__gte=F("data_entrada"),
                    )
                    | (~Q(estado="concluida") & Q(data_conclusao__isnull=True))
                ),
                name="ordem_conclusao_coerente",
            ),
        ]

    def __str__(self):
        return f"Ordem n.º {self.pk} - {self.veiculo.matricula}"

    def get_absolute_url(self):
        return reverse("ordem_detalhe", args=[self.pk])

    def clean(self):
        erros = {}
        concluida = self.estado == self.Estado.CONCLUIDA
        if self.data_entrada and self.data_prevista and self.data_prevista < self.data_entrada:
            erros["data_prevista"] = "A data prevista não pode ser anterior à entrada."
        if concluida and not self.data_conclusao:
            erros["data_conclusao"] = "Indique a data de conclusão de uma ordem concluída."
        elif self.data_conclusao and not concluida:
            erros["data_conclusao"] = "Só uma ordem concluída pode ter data de conclusão."
        elif self.data_conclusao and self.data_entrada and self.data_conclusao < self.data_entrada:
            erros["data_conclusao"] = "A conclusão não pode ser anterior à entrada."
        elif self.data_conclusao and self.data_conclusao > timezone.localdate():
            erros["data_conclusao"] = "A data de conclusão não pode estar no futuro."
        if erros:
            raise ValidationError(erros)

    @property
    def atrasada(self):
        return self.estado in self.ESTADOS_ABERTOS and self.data_prevista < timezone.localdate()

    @property
    def total_servicos(self):
        return sum((linha.preco for linha in self.linhas.all()), Decimal("0"))

    @property
    def total(self):
        return self.total_servicos + self.custo_pecas


class ServicoOrdem(models.Model):
    """Guarda o preço cobrado, para que alterar a tabela de preços não mude ordens antigas."""

    ordem = models.ForeignKey(OrdemReparacao, on_delete=models.CASCADE, related_name="linhas")
    servico = models.ForeignKey(
        Servico, on_delete=models.PROTECT, related_name="linhas", verbose_name="serviço"
    )
    preco = models.DecimalField(
        "preço cobrado (€)",
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        verbose_name = "serviço da ordem"
        verbose_name_plural = "serviços da ordem"
        constraints = [
            models.UniqueConstraint(fields=["ordem", "servico"], name="servico_unico_por_ordem"),
            models.CheckConstraint(condition=Q(preco__gte=0), name="linha_preco_nao_negativo"),
        ]

    def __str__(self):
        return f"{self.servico.nome} ({self.preco} €)"
