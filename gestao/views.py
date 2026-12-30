from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Count, ProtectedError, Q
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import ClienteForm, OrdemForm, ServicoForm, VeiculoForm
from .models import Cliente, OrdemReparacao, Servico, Veiculo


class PainelView(LoginRequiredMixin, TemplateView):
    template_name = "gestao/painel.html"

    def get_context_data(self, **kwargs):
        abertas = OrdemReparacao.objects.filter(estado__in=OrdemReparacao.ESTADOS_ABERTOS)
        return super().get_context_data(
            total_clientes=Cliente.objects.count(),
            total_veiculos=Veiculo.objects.count(),
            total_abertas=abertas.count(),
            total_atrasadas=abertas.filter(data_prevista__lt=timezone.localdate()).count(),
            proximas=abertas.select_related("veiculo__cliente").order_by("data_prevista")[:8],
            **kwargs,
        )


class PesquisaListView(LoginRequiredMixin, ListView):
    paginate_by = 10
    campos_pesquisa = []

    def get_queryset(self):
        queryset = super().get_queryset()
        self.termo = self.request.GET.get("q", "").strip()
        if self.termo:
            filtro = Q()
            for campo in self.campos_pesquisa:
                filtro |= Q(**{f"{campo}__icontains": self.termo})
            queryset = queryset.filter(filtro)
        return queryset

    def get_context_data(self, **kwargs):
        return super().get_context_data(termo=self.termo, **kwargs)


class FormularioMixin(LoginRequiredMixin, SuccessMessageMixin):
    template_name = "gestao/formulario.html"
    success_message = "Registo guardado com sucesso."
    url_lista = None
    campo_inicial = None

    def get_initial(self):
        initial = super().get_initial()
        valor = self.request.GET.get(self.campo_inicial, "") if self.campo_inicial else ""
        if valor.isdecimal():
            initial[self.campo_inicial] = valor
        return initial

    def get_context_data(self, **kwargs):
        acao = "Editar" if self.object else "Criar"
        return super().get_context_data(
            titulo=f"{acao} {self.model._meta.verbose_name}",
            url_voltar=self.object.get_absolute_url() if self.object else reverse(self.url_lista),
            **kwargs,
        )


class ApagarView(LoginRequiredMixin, DeleteView):
    template_name = "gestao/confirmar_apagar.html"

    def form_valid(self, form):
        try:
            resposta = super().form_valid(form)
        except ProtectedError:
            messages.error(
                self.request, "Não é possível apagar: existem outros registos associados."
            )
            return redirect(self.object.get_absolute_url())
        messages.success(self.request, "Registo apagado com sucesso.")
        return resposta


class ClienteListView(PesquisaListView):
    queryset = Cliente.objects.annotate(num_veiculos=Count("veiculos")).order_by("nome", "pk")
    campos_pesquisa = ["nome", "nif", "telefone"]


class ClienteDetailView(LoginRequiredMixin, DetailView):
    model = Cliente


class ClienteCreateView(FormularioMixin, CreateView):
    model = Cliente
    form_class = ClienteForm
    url_lista = "cliente_lista"


class ClienteUpdateView(FormularioMixin, UpdateView):
    model = Cliente
    form_class = ClienteForm


class ClienteDeleteView(ApagarView):
    model = Cliente
    success_url = reverse_lazy("cliente_lista")


class VeiculoListView(PesquisaListView):
    queryset = Veiculo.objects.select_related("cliente")
    campos_pesquisa = ["matricula", "marca", "modelo", "cliente__nome"]


class VeiculoDetailView(LoginRequiredMixin, DetailView):
    queryset = Veiculo.objects.select_related("cliente")


class VeiculoCreateView(FormularioMixin, CreateView):
    model = Veiculo
    form_class = VeiculoForm
    url_lista = "veiculo_lista"
    campo_inicial = "cliente"


class VeiculoUpdateView(FormularioMixin, UpdateView):
    model = Veiculo
    form_class = VeiculoForm


class VeiculoDeleteView(ApagarView):
    model = Veiculo
    success_url = reverse_lazy("veiculo_lista")


class ServicoListView(PesquisaListView):
    model = Servico
    campos_pesquisa = ["nome", "descricao"]


class ServicoDetailView(LoginRequiredMixin, DetailView):
    model = Servico


class ServicoCreateView(FormularioMixin, CreateView):
    model = Servico
    form_class = ServicoForm
    url_lista = "servico_lista"


class ServicoUpdateView(FormularioMixin, UpdateView):
    model = Servico
    form_class = ServicoForm


class ServicoDeleteView(ApagarView):
    model = Servico
    success_url = reverse_lazy("servico_lista")


class OrdemListView(PesquisaListView):
    queryset = OrdemReparacao.objects.select_related("veiculo__cliente").prefetch_related("linhas")
    campos_pesquisa = ["veiculo__matricula", "veiculo__cliente__nome", "problema"]

    def get_queryset(self):
        queryset = super().get_queryset()
        self.estado = self.request.GET.get("estado", "")
        self.atrasadas = self.request.GET.get("atrasadas") == "1"
        if self.estado in OrdemReparacao.Estado.values:
            queryset = queryset.filter(estado=self.estado)
        if self.atrasadas:
            queryset = queryset.filter(
                estado__in=OrdemReparacao.ESTADOS_ABERTOS,
                data_prevista__lt=timezone.localdate(),
            )
        return queryset

    def get_context_data(self, **kwargs):
        return super().get_context_data(
            estados=OrdemReparacao.Estado.choices,
            estado=self.estado,
            atrasadas=self.atrasadas,
            **kwargs,
        )


class OrdemDetailView(LoginRequiredMixin, DetailView):
    queryset = OrdemReparacao.objects.select_related("veiculo__cliente").prefetch_related(
        "linhas__servico"
    )


class OrdemCreateView(FormularioMixin, CreateView):
    model = OrdemReparacao
    form_class = OrdemForm
    url_lista = "ordem_lista"
    campo_inicial = "veiculo"


class OrdemUpdateView(FormularioMixin, UpdateView):
    model = OrdemReparacao
    form_class = OrdemForm


class OrdemDeleteView(ApagarView):
    model = OrdemReparacao
    success_url = reverse_lazy("ordem_lista")
