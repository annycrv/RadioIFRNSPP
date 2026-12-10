from django.test import TestCase
from django.urls import reverse

from radio.forms import PedidoModelForm
from radio.models import (
    Pedido,
    EquipeConfig,
    MembroEquipe,
)
from usuarios.models import Usuario


class PedidoTemplateTests(TestCase):

    def setUp(self):
        self.usuario = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )
        self.client.force_login(self.usuario)

    def test_pagina_pedidos_carrega_script_apenas_uma_vez(self):
        resposta = self.client.get(reverse("radio:pedidos"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta,
            '/static/radio/js/script.js',
            count=1,
        )

    def test_cadastro_ajax_sem_data_registra_data_automaticamente(self):
        resposta = self.client.post(
            reverse("radio:pedido_ajax"),
            {
                "nome": "Ana",
                "musica": "Música teste",
                "artista": "Banda teste",
                "horario_desejado": "08:30",
                "mensagem": "",
            },
        )

        pedido = Pedido.objects.get(musica="Música teste")

        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.json()["sucesso"])
        self.assertIsNotNone(pedido.data_pedido)
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertNotIn("data_pedido", PedidoModelForm().fields)

        resposta_meus_pedidos = self.client.get(
            reverse("dashboard:meus_pedidos")
        )

        self.assertContains(resposta_meus_pedidos, pedido.musica)


class SobreTests(TestCase):

    def test_sobre_exibe_texto_e_membros_do_banco(self):
        EquipeConfig.objects.create(
            texto_equipe="Texto administrável",
        )
        MembroEquipe.objects.create(
            nome="Ana Silva",
            cargo="Coordenadora",
            ordem=1,
        )

        resposta = self.client.get(reverse("radio:sobre"))

        self.assertContains(resposta, "Texto administrável")
        self.assertContains(resposta, "Ana Silva")
        self.assertContains(resposta, "Coordenadora")

    def test_sobre_exibe_apresentacao_em_paragrafos(self):
        EquipeConfig.objects.create(
            texto_apresentacao="Primeiro parágrafo.\n\nSegundo parágrafo.",
        )

        resposta = self.client.get(reverse("radio:sobre"))

        self.assertContains(resposta, "Primeiro parágrafo.")
        self.assertContains(resposta, "Segundo parágrafo.")

    def test_sobre_exibe_apenas_quatro_integrantes(self):
        for indice in range(5):
            MembroEquipe.objects.create(
                nome=f"Pessoa {indice}",
                cargo="Integrante",
                ordem=indice,
            )

        resposta = self.client.get(reverse("radio:sobre"))

        self.assertContains(resposta, "Pessoa 0")
        self.assertContains(resposta, "Pessoa 3")
        self.assertNotContains(resposta, "Pessoa 4")
