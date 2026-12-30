from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from gestao.models import Cliente, OrdemReparacao, Servico, Veiculo


class Command(BaseCommand):
    help = "Carrega dados fictícios de demonstração numa base de dados vazia."

    @transaction.atomic
    def handle(self, *args, **options):
        if Cliente.objects.exists() or Servico.objects.exists():
            self.stdout.write("Já existem dados: nada foi alterado.")
            return

        hoje = timezone.localdate()
        servicos = [
            Servico.objects.create(nome=nome, preco=Decimal(preco), descricao=descricao)
            for nome, preco, descricao in [
                ("Mudança de óleo", "45.00", "Óleo e filtro."),
                ("Revisão geral", "120.00", "Verificação de 30 pontos."),
                ("Pastilhas de travão", "65.00", "Substituição no eixo dianteiro."),
                ("Diagnóstico eletrónico", "35.00", "Leitura de códigos de erro."),
                ("Alinhamento de direção", "40.00", "Alinhamento às quatro rodas."),
            ]
        ]
        clientes = [
            Cliente.objects.create(nome=nome, nif=nif, telefone=telefone, email=email)
            for nome, nif, telefone, email in [
                ("Cliente Exemplo Um", "123456789", "910000001", "um@example.com"),
                ("Cliente Exemplo Dois", "111111110", "910000002", "dois@example.com"),
                ("Transportes Exemplo, Lda.", "500000000", "210000003", "frota@example.com"),
            ]
        ]
        veiculos = [
            Veiculo.objects.create(
                cliente=clientes[dono], matricula=matricula, marca=marca, modelo=modelo,
                ano=ano, quilometros=km,
            )
            for dono, matricula, marca, modelo, ano, km in [
                (0, "AA-01-BB", "Renault", "Clio", 2020, 48200),
                (1, "12-CD-34", "Volkswagen", "Golf", 2009, 187500),
                (2, "AE-22-FG", "Peugeot", "Partner", 2021, 96300),
                (2, "AF-33-GH", "Citroën", "Berlingo", 2022, 71400),
            ]
        ]
        estado = OrdemReparacao.Estado
        for veiculo, problema, situacao, entrada, prevista, conclusao, pecas, escolhidos in [
            (0, "Luz do motor acesa.", estado.EM_CURSO, -2, 1, None, "0", [3]),
            (1, "Ruído ao travar.", estado.PENDENTE, -6, -1, None, "38.50", [2]),
            (2, "Revisão dos 100 000 km.", estado.PENDENTE, 0, 4, None, "0", [0, 1]),
            (3, "Direção puxa para a direita.", estado.CONCLUIDA, -12, -10, -10, "0", [4]),
        ]:
            ordem = OrdemReparacao.objects.create(
                veiculo=veiculos[veiculo],
                problema=problema,
                estado=situacao,
                data_entrada=hoje + timedelta(days=entrada),
                data_prevista=hoje + timedelta(days=prevista),
                data_conclusao=hoje + timedelta(days=conclusao) if conclusao is not None else None,
                custo_pecas=Decimal(pecas),
            )
            for indice in escolhidos:
                ordem.linhas.create(servico=servicos[indice], preco=servicos[indice].preco)

        self.stdout.write(self.style.SUCCESS("Dados de demonstração carregados."))
