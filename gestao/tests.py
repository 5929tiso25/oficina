from datetime import timedelta
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Cliente, OrdemReparacao, Servico, ServicoOrdem, Veiculo


class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.hoje = timezone.localdate()
        cls.utilizador = get_user_model().objects.create_user("mecanico")
        cls.cliente = Cliente.objects.create(nome="Ana", nif="123456789", telefone="910000001")
        cls.veiculo = Veiculo.objects.create(
            cliente=cls.cliente, matricula="AA-01-BB", marca="Renault", modelo="Clio", ano=2020
        )
        cls.servico = Servico.objects.create(nome="Óleo", preco=Decimal("45.00"))
        cls.ordem = OrdemReparacao.objects.create(
            veiculo=cls.veiculo,
            problema="Ruído",
            data_entrada=cls.hoje - timedelta(days=5),
            data_prevista=cls.hoje - timedelta(days=1),
        )
        cls.ordem.linhas.create(servico=cls.servico, preco=cls.servico.preco)

    def setUp(self):
        self.client.force_login(self.utilizador)

    def dados_ordem(self, **alteracoes):
        return {
            "veiculo": self.veiculo.pk,
            "problema": "Travões",
            "servicos": [self.servico.pk],
            "custo_pecas": "10.00",
            "estado": "pendente",
            "data_entrada": self.hoje.isoformat(),
            "data_prevista": self.hoje.isoformat(),
            "data_conclusao": "",
            **alteracoes,
        }


class AcessoTests(BaseTestCase):
    def test_todas_as_rotas_exigem_login(self):
        self.client.logout()
        rotas = [reverse("painel")]
        for nome, pk in [
            ("cliente", self.cliente.pk),
            ("veiculo", self.veiculo.pk),
            ("servico", self.servico.pk),
            ("ordem", self.ordem.pk),
        ]:
            rotas += [reverse(f"{nome}_lista"), reverse(f"{nome}_criar")]
            rotas += [reverse(f"{nome}_{acao}", args=[pk]) for acao in ("detalhe", "editar", "apagar")]
        for rota in rotas:
            for metodo in (self.client.get, self.client.post):
                with self.subTest(rota=rota, metodo=metodo.__name__):
                    self.assertRedirects(metodo(rota), f"{reverse('login')}?next={rota}")
        self.assertTrue(OrdemReparacao.objects.filter(pk=self.ordem.pk).exists())

    def test_login_e_logout(self):
        self.client.logout()
        self.utilizador.set_password("segredo-de-teste")
        self.utilizador.save()
        credenciais = {"username": "mecanico", "password": "segredo-de-teste"}
        self.assertRedirects(self.client.post(reverse("login"), credenciais), reverse("painel"))
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertEqual(self.client.get(reverse("painel")).status_code, 302)

    def test_modelos_registados_no_admin(self):
        for modelo in (Cliente, Veiculo, Servico, OrdemReparacao, ServicoOrdem):
            self.assertTrue(admin.site.is_registered(modelo))


class CrudTests(BaseTestCase):
    def test_paginas_abrem(self):
        for nome, pk in [
            ("cliente", self.cliente.pk),
            ("veiculo", self.veiculo.pk),
            ("servico", self.servico.pk),
            ("ordem", self.ordem.pk),
        ]:
            rotas = [reverse(f"{nome}_lista"), reverse(f"{nome}_criar")]
            rotas += [reverse(f"{nome}_{acao}", args=[pk]) for acao in ("detalhe", "editar", "apagar")]
            for rota in rotas:
                with self.subTest(rota=rota):
                    self.assertEqual(self.client.get(rota).status_code, 200)

    def test_ciclo_completo_de_cliente(self):
        dados = {"nome": "Rui", "nif": "111111110", "telefone": "910000002", "email": ""}
        self.client.post(reverse("cliente_criar"), dados)
        cliente = Cliente.objects.get(nif="111111110")
        self.client.post(reverse("cliente_editar", args=[cliente.pk]), {**dados, "nome": "Rui Sá"})
        cliente.refresh_from_db()
        self.assertEqual(cliente.nome, "Rui Sá")
        self.client.post(reverse("cliente_apagar", args=[cliente.pk]))
        self.assertFalse(Cliente.objects.filter(pk=cliente.pk).exists())

    def test_cliente_com_veiculos_nao_e_apagado(self):
        resposta = self.client.post(
            reverse("cliente_apagar", args=[self.cliente.pk]), follow=True
        )
        self.assertContains(resposta, "Não é possível apagar")
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_ordem_calcula_total(self):
        self.client.post(reverse("ordem_criar"), self.dados_ordem())
        self.assertEqual(OrdemReparacao.objects.get(problema="Travões").total, Decimal("55.00"))

    def test_preco_antigo_mantem_se_ao_editar(self):
        Servico.objects.filter(pk=self.servico.pk).update(preco=Decimal("99.00"), ativo=False)
        resposta = self.client.post(
            reverse("ordem_editar", args=[self.ordem.pk]), self.dados_ordem()
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(self.ordem.linhas.get().preco, Decimal("45.00"))


class FiltroTests(BaseTestCase):
    def test_pesquisa_de_clientes(self):
        Cliente.objects.create(nome="Rui", nif="111111110", telefone="910000002")
        resposta = self.client.get(reverse("cliente_lista"), {"q": "ana"})
        self.assertQuerySetEqual(resposta.context["object_list"], [self.cliente])

    def test_filtros_de_ordens(self):
        futura = OrdemReparacao.objects.create(
            veiculo=self.veiculo, problema="Revisão", estado="em_curso", data_prevista=self.hoje
        )
        rota = reverse("ordem_lista")
        resposta = self.client.get(rota, {"atrasadas": "1"})
        self.assertQuerySetEqual(resposta.context["object_list"], [self.ordem])
        resposta = self.client.get(rota, {"estado": "em_curso"})
        self.assertQuerySetEqual(resposta.context["object_list"], [futura])

    def test_paginacao_mantem_a_pesquisa(self):
        for numero in range(12):
            Servico.objects.create(nome=f"Teste {numero}", preco=1)
        resposta = self.client.get(reverse("servico_lista"), {"q": "Teste"})
        self.assertContains(resposta, "?q=Teste&amp;page=2")


class ValidacaoTests(BaseTestCase):
    def assertInvalido(self, rota, dados, campo):
        resposta = self.client.post(rota, dados)
        self.assertEqual(resposta.status_code, 200)
        self.assertIn(campo, resposta.context["form"].errors)

    def test_nif_invalido(self):
        for nif in ("123456780", "12345678", "abcdefghi", self.cliente.nif):
            with self.subTest(nif=nif):
                dados = {"nome": "X", "nif": nif, "telefone": "910000002"}
                self.assertInvalido(reverse("cliente_criar"), dados, "nif")

    def test_preco_negativo(self):
        self.assertInvalido(reverse("servico_criar"), {"nome": "X", "preco": "-1"}, "preco")

    def test_veiculo(self):
        dados = {
            "cliente": self.cliente.pk, "matricula": "cc 02 dd", "marca": "Fiat",
            "modelo": "Uno", "ano": 1990, "quilometros": 10,
        }
        rota = reverse("veiculo_criar")
        self.assertInvalido(rota, {**dados, "quilometros": -1}, "quilometros")
        self.assertInvalido(rota, {**dados, "ano": 1800}, "ano")
        self.assertInvalido(rota, {**dados, "matricula": "123"}, "matricula")
        self.assertInvalido(rota, {**dados, "matricula": "aa01bb"}, "matricula")
        self.client.post(rota, dados)
        self.assertTrue(Veiculo.objects.filter(matricula="CC-02-DD").exists())

    def test_ordem_incoerente(self):
        ontem = (self.hoje - timedelta(days=1)).isoformat()
        amanha = (self.hoje + timedelta(days=1)).isoformat()
        for alteracoes, campo in [
            ({"custo_pecas": "-1"}, "custo_pecas"),
            ({"servicos": []}, "servicos"),
            ({"data_prevista": ontem}, "data_prevista"),
            ({"estado": "concluida"}, "data_conclusao"),
            ({"data_conclusao": self.hoje.isoformat()}, "data_conclusao"),
            ({"estado": "concluida", "data_conclusao": ontem}, "data_conclusao"),
            ({"estado": "concluida", "data_conclusao": amanha}, "data_conclusao"),
        ]:
            with self.subTest(alteracoes=alteracoes):
                self.assertInvalido(
                    reverse("ordem_criar"), self.dados_ordem(**alteracoes), campo
                )

    def test_base_de_dados_recusa_valores_invalidos(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Servico.objects.create(nome="Negativo", preco=Decimal("-1"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            OrdemReparacao.objects.filter(pk=self.ordem.pk).update(estado="concluida")


class DemoTests(TestCase):
    def test_dados_validos_e_sem_duplicados(self):
        call_command("carregar_demo", verbosity=0)
        for modelo in (Cliente, Veiculo, Servico, OrdemReparacao):
            for objeto in modelo.objects.all():
                objeto.full_clean()
        total = Cliente.objects.count()
        call_command("carregar_demo", verbosity=0)
        self.assertEqual(Cliente.objects.count(), total)
