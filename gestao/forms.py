from django import forms
from django.db import transaction
from django.db.models import Q

from .models import Cliente, OrdemReparacao, Servico, Veiculo


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nome, campo in self.fields.items():
            widget = campo.widget
            if isinstance(widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
                classe = "form-check-input"
            elif isinstance(widget, forms.Select):
                classe = "form-select"
            else:
                classe = "form-control"
            if self.is_bound and nome in self.errors:
                classe += " is-invalid"
            widget.attrs["class"] = classe


class ClienteForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nome", "nif", "telefone", "email"]


class VeiculoForm(BootstrapMixin, forms.ModelForm):
    # Mais largo do que no modelo, para aceitar espaços antes da normalização.
    matricula = forms.CharField(label="Matrícula", max_length=12, help_text="Exemplo: AA-00-BB")

    class Meta:
        model = Veiculo
        fields = ["cliente", "matricula", "marca", "modelo", "ano", "quilometros"]

    def clean_matricula(self):
        valor = self.cleaned_data["matricula"].upper().replace(" ", "").replace("-", "")
        return "-".join(valor[i : i + 2] for i in range(0, len(valor), 2))


class ServicoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Servico
        fields = ["nome", "descricao", "preco", "ativo"]
        widgets = {"descricao": forms.Textarea(attrs={"rows": 3})}


class OrdemForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = OrdemReparacao
        fields = [
            "veiculo",
            "problema",
            "servicos",
            "custo_pecas",
            "estado",
            "data_entrada",
            "data_prevista",
            "data_conclusao",
        ]
        widgets = {
            "problema": forms.Textarea(attrs={"rows": 3}),
            "servicos": forms.CheckboxSelectMultiple,
            "data_entrada": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "data_prevista": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "data_conclusao": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["veiculo"].queryset = Veiculo.objects.all()
        disponiveis = Q(ativo=True)
        if self.instance.pk:
            disponiveis |= Q(linhas__ordem=self.instance)
        self.fields["servicos"].queryset = Servico.objects.filter(disponiveis).distinct()

    def save(self, commit=True):
        with transaction.atomic():
            return super().save(commit)

    def _save_m2m(self):
        """Mantém o preço dos serviços já registados e fixa o atual nos novos."""
        escolhidos = self.cleaned_data["servicos"]
        self.instance.linhas.exclude(servico__in=escolhidos).delete()
        for servico in escolhidos:
            self.instance.linhas.get_or_create(servico=servico, defaults={"preco": servico.preco})
