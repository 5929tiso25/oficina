from django.contrib import admin

from .models import Cliente, OrdemReparacao, Servico, ServicoOrdem, Veiculo


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nome", "nif", "telefone", "email"]
    search_fields = ["nome", "nif"]


@admin.register(Veiculo)
class VeiculoAdmin(admin.ModelAdmin):
    list_display = ["matricula", "marca", "modelo", "ano", "cliente"]
    list_filter = ["marca"]
    search_fields = ["matricula", "cliente__nome"]


@admin.register(Servico)
class ServicoAdmin(admin.ModelAdmin):
    list_display = ["nome", "preco", "ativo"]
    list_filter = ["ativo"]
    search_fields = ["nome"]


class ServicoOrdemInline(admin.TabularInline):
    model = ServicoOrdem
    extra = 1


@admin.register(OrdemReparacao)
class OrdemReparacaoAdmin(admin.ModelAdmin):
    list_display = ["id", "veiculo", "estado", "data_entrada", "data_prevista"]
    list_filter = ["estado", "data_entrada"]
    search_fields = ["veiculo__matricula", "veiculo__cliente__nome"]
    inlines = [ServicoOrdemInline]


@admin.register(ServicoOrdem)
class ServicoOrdemAdmin(admin.ModelAdmin):
    list_display = ["ordem", "servico", "preco"]
