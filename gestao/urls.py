from django.urls import path

from . import views

urlpatterns = [
    path("", views.PainelView.as_view(), name="painel"),
    path("clientes/", views.ClienteListView.as_view(), name="cliente_lista"),
    path("clientes/novo/", views.ClienteCreateView.as_view(), name="cliente_criar"),
    path("clientes/<int:pk>/", views.ClienteDetailView.as_view(), name="cliente_detalhe"),
    path("clientes/<int:pk>/editar/", views.ClienteUpdateView.as_view(), name="cliente_editar"),
    path("clientes/<int:pk>/apagar/", views.ClienteDeleteView.as_view(), name="cliente_apagar"),
    path("veiculos/", views.VeiculoListView.as_view(), name="veiculo_lista"),
    path("veiculos/novo/", views.VeiculoCreateView.as_view(), name="veiculo_criar"),
    path("veiculos/<int:pk>/", views.VeiculoDetailView.as_view(), name="veiculo_detalhe"),
    path("veiculos/<int:pk>/editar/", views.VeiculoUpdateView.as_view(), name="veiculo_editar"),
    path("veiculos/<int:pk>/apagar/", views.VeiculoDeleteView.as_view(), name="veiculo_apagar"),
    path("servicos/", views.ServicoListView.as_view(), name="servico_lista"),
    path("servicos/novo/", views.ServicoCreateView.as_view(), name="servico_criar"),
    path("servicos/<int:pk>/", views.ServicoDetailView.as_view(), name="servico_detalhe"),
    path("servicos/<int:pk>/editar/", views.ServicoUpdateView.as_view(), name="servico_editar"),
    path("servicos/<int:pk>/apagar/", views.ServicoDeleteView.as_view(), name="servico_apagar"),
    path("ordens/", views.OrdemListView.as_view(), name="ordem_lista"),
    path("ordens/nova/", views.OrdemCreateView.as_view(), name="ordem_criar"),
    path("ordens/<int:pk>/", views.OrdemDetailView.as_view(), name="ordem_detalhe"),
    path("ordens/<int:pk>/editar/", views.OrdemUpdateView.as_view(), name="ordem_editar"),
    path("ordens/<int:pk>/apagar/", views.OrdemDeleteView.as_view(), name="ordem_apagar"),
]
