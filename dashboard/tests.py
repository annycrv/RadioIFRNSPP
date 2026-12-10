from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from dashboard.models import Atividade
from radio.models import (
    Apresentador,
    Episodio,
    Pedido,
    Programa,
    Sugestao,
    EquipeConfig,
    MembroEquipe,
)
from usuarios.models import Usuario


class PedidoDashboardTests(TestCase):

    def setUp(self):
        self.usuario = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )
        self.client.force_login(self.usuario)

    def criar_pedido(self, **alteracoes):
        dados = {
            "nome": "Ana",
            "musica": "Música teste",
            "artista": "Banda teste",
            "horario_desejado": "08:30",
            "mensagem": "Observação",
        }
        dados.update(alteracoes)
        return Pedido.objects.create(**dados)

    def test_pesquisa_e_status_funcionam_juntos(self):
        pedido = self.criar_pedido(status="aprovado")
        self.criar_pedido(nome="Outro", status="pendente")
        self.criar_pedido(
            nome="Outra pessoa",
            musica="Outra música",
            artista="Outro artista",
            status="aprovado",
        )

        resposta = self.client.get(
            reverse("dashboard:ajax_listar_pedidos"),
            {"f": "banda", "status": "aprovado"},
        )

        self.assertContains(resposta, pedido.musica)
        self.assertNotContains(resposta, "Outro")

    def test_status_sao_atualizados_por_transicoes_validas(self):
        pedido = self.criar_pedido()

        resposta = self.client.post(
            reverse(
                "dashboard:pedidos_atualizar_status",
                args=[pedido.id, "aprovado"],
            )
        )
        pedido.refresh_from_db()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(pedido.status, "aprovado")
        self.assertTrue(
            Atividade.objects.filter(
                tipo="pedido_aprovado",
                conteudo=pedido.musica,
            ).exists()
        )

        resposta = self.client.post(
            reverse(
                "dashboard:pedidos_atualizar_status",
                args=[pedido.id, "executado"],
            )
        )
        pedido.refresh_from_db()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(pedido.status, "executado")
        self.assertTrue(
            Atividade.objects.filter(
                tipo="pedido_executado",
                conteudo=pedido.musica,
            ).exists()
        )

        pedido_recusado = self.criar_pedido()
        resposta = self.client.post(
            reverse(
                "dashboard:pedidos_atualizar_status",
                args=[pedido_recusado.id, "recusado"],
            )
        )
        pedido_recusado.refresh_from_db()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(pedido_recusado.status, "recusado")

    def test_exclusao_remove_pedido(self):
        pedido = self.criar_pedido()

        resposta = self.client.post(
            reverse("dashboard:pedidos_remover", args=[pedido.id])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(Pedido.objects.filter(id=pedido.id).exists())

    def test_detalhes_existem_e_status_inicial_e_pendente(self):
        pedido = self.criar_pedido()

        resposta = self.client.get(
            reverse("dashboard:pedido_detalhar", args=[pedido.id])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, pedido.musica)
        self.assertEqual(pedido.status, "pendente")

    def test_tabela_exibe_data_automaticamente(self):
        pedido = self.criar_pedido()

        resposta = self.client.get(reverse("dashboard:pedidos"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Data do pedido")
        self.assertContains(
            resposta,
            timezone.localtime(pedido.data_pedido).strftime(
                "%d/%m/%Y %H:%M"
            ),
        )


class DashboardIndexTests(TestCase):

    def setUp(self):
        self.usuario = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )
        self.client.force_login(self.usuario)

    def test_dashboard_sem_dados_exibe_estados_vazios(self):
        resposta = self.client.get(reverse("dashboard:index"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta,
            "Nenhum programa recebeu curtidas ainda.",
        )
        self.assertContains(
            resposta,
            "Nenhuma atividade registrada ainda.",
        )

    def test_grafico_usa_curtidas_reais_ordenadas(self):
        programa_mais_curtido = Programa.objects.create(
            nome_programa="Programa A",
            descricao_programa="Descrição A",
        )
        programa_menos_curtido = Programa.objects.create(
            nome_programa="Programa B",
            descricao_programa="Descrição B",
        )
        usuarios = [
            Usuario.objects.create_user(
                username=f"user{i}",
                email=f"user{i}@example.com",
                password="senha",
            )
            for i in range(3)
        ]

        programa_mais_curtido.curtidas.add(usuarios[0], usuarios[1])
        programa_menos_curtido.curtidas.add(usuarios[2])

        resposta = self.client.get(reverse("dashboard:index"))
        programas = resposta.context["programas_mais_curtidos"]

        self.assertEqual(
            [programa.nome_programa for programa in programas],
            ["Programa A", "Programa B"],
        )
        self.assertEqual(programas[0].total_curtidas, 2)
        self.assertEqual(programas[1].total_curtidas, 1)
        self.assertEqual(programas[0].percentual_curtidas, 100)
        self.assertEqual(programas[1].percentual_curtidas, 50)

    def test_indicadores_usam_registros_reais(self):
        programa = Programa.objects.create(
            nome_programa="Programa",
            descricao_programa="Descrição",
        )
        Episodio.objects.create(
            programa=programa,
            titulo="Episódio",
            descricao="Descrição",
        )
        Pedido.objects.create(
            nome="Ana",
            musica="Música pendente",
            artista="Artista",
            horario_desejado="08:30",
            status="pendente",
        )
        Pedido.objects.create(
            nome="Bia",
            musica="Música aprovada",
            artista="Artista",
            horario_desejado="10:20",
            status="aprovado",
        )
        Pedido.objects.create(
            nome="Caio",
            musica="Música executada",
            artista="Artista",
            horario_desejado="14:30",
            status="executado",
        )

        resposta = self.client.get(reverse("dashboard:index"))

        self.assertEqual(resposta.context["total_episodios"], 1)
        self.assertEqual(resposta.context["total_pedidos_pendentes"], 1)
        self.assertEqual(resposta.context["total_pedidos_aprovados"], 1)
        self.assertEqual(resposta.context["total_reproducoes"], 1)

    def test_atividades_recentes_sao_ordenadas(self):
        Atividade.objects.create(
            tipo="programa_cadastrado",
            conteudo="Programa antigo",
        )
        Atividade.objects.create(
            tipo="pedido_aprovado",
            conteudo="Música recente",
        )
        Atividade.objects.filter(
            conteudo="Programa antigo"
        ).update(
            criado_em=timezone.now() - timedelta(days=1)
        )

        resposta = self.client.get(reverse("dashboard:index"))
        atividades = resposta.context["atividades_recentes"]

        self.assertEqual(atividades[0].conteudo, "Música recente")
        self.assertEqual(atividades[1].conteudo, "Programa antigo")

    def test_dashboard_limita_atividades_a_cinco(self):
        for indice in range(7):
            Atividade.objects.create(
                tipo="programa_cadastrado",
                conteudo=f"Programa {indice}",
            )

        resposta = self.client.get(reverse("dashboard:index"))

        self.assertEqual(
            len(resposta.context["atividades_recentes"]),
            5,
        )

    def test_grafico_limita_programas_a_cinco(self):
        usuarios = [
            Usuario.objects.create_user(
                username=f"curtidor{i}",
                email=f"curtidor{i}@example.com",
                password="senha",
            )
            for i in range(6)
        ]

        for indice in range(6):
            programa = Programa.objects.create(
                nome_programa=f"Programa {indice}",
                descricao_programa="Descrição",
            )
            programa.curtidas.add(*usuarios[:indice + 1])

        resposta = self.client.get(reverse("dashboard:index"))

        self.assertEqual(
            len(resposta.context["programas_mais_curtidos"]),
            5,
        )

    def test_pesquisas_ajax_filtram_registros(self):
        apresentador = Apresentador.objects.create(
            nome="Apresentador alvo",
            descricao="Descrição",
        )
        programa = Programa.objects.create(
            nome_programa="Programa alvo",
            descricao_programa="Descrição",
            apresentador_programa=apresentador,
        )
        Episodio.objects.create(
            programa=programa,
            titulo="Episódio alvo",
            descricao="Descrição",
        )
        Sugestao.objects.create(
            nome="Pessoa alvo",
            comentario="Comentário",
        )
        Pedido.objects.create(
            nome="Pessoa",
            musica="Música alvo",
            artista="Artista",
            horario_desejado="08:30",
        )
        Usuario.objects.create_user(
            username="usuario-alvo",
            email="alvo@example.com",
            password="senha",
        )

        urls = [
            reverse("dashboard:ajax_listar_apresentadores"),
            reverse("dashboard:ajax_listar_programas"),
            reverse("dashboard:ajax_listar_episodios"),
            reverse("dashboard:ajax_listar_sugestoes"),
            reverse("dashboard:ajax_listar_pedidos"),
            reverse("usuarios:ajax_listar_usuarios"),
        ]

        for url in urls:
            resposta = self.client.get(url, {"f": "alvo"})
            self.assertEqual(resposta.status_code, 200)
            self.assertContains(resposta, "alvo")

    def test_episodios_de_programa_preservam_contexto_de_retorno(self):
        programa = Programa.objects.create(
            nome_programa="Programa",
            descricao_programa="Descrição",
        )

        resposta = self.client.get(
            reverse(
                "dashboard:episodios_programa",
                args=[programa.id],
            ),
            {"next": "/dashboard/programas/?page=2&f=radio"},
        )

        self.assertContains(
            resposta,
            "/dashboard/programas/?page=2&amp;f=radio",
        )

    def test_contexto_programas_usa_rota_principal_no_ajax(self):
        resposta_ajax = self.client.get(
            reverse("dashboard:ajax_listar_programas"),
            {"page": "2", "f": "radio"},
        )

        self.assertEqual(
            resposta_ajax.context["url_contexto_programas"],
            "/dashboard/programas/?page=2&f=radio",
        )
        self.assertNotIn(
            "/dashboard/programas/ajax/",
            resposta_ajax.context["url_contexto_programas"],
        )

    def test_listagem_programas_normal_e_ajax_tem_respostas_distintas(self):
        resposta_completa = self.client.get(
            reverse("dashboard:programas")
        )
        resposta_ajax = self.client.get(
            reverse("dashboard:ajax_listar_programas")
        )

        self.assertContains(resposta_completa, 'id="sidebarMenu"')
        self.assertNotContains(resposta_ajax, 'id="sidebarMenu"')


class MeusPedidosTests(TestCase):

    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="ana",
            email="ana@example.com",
            password="senha",
            first_name="Ana",
            last_name="Silva",
        )
        self.outro_usuario = Usuario.objects.create_user(
            username="bia",
            email="bia@example.com",
            password="senha",
        )
        self.client.force_login(self.usuario)

    def criar_pedido(self, usuario, musica):
        return Pedido.objects.create(
            usuario=usuario,
            nome=usuario.get_full_name() or usuario.username,
            musica=musica,
            artista="Artista",
            horario_desejado="08:30",
        )

    def test_pagina_lista_apenas_pedidos_do_usuario(self):
        pedido_proprio = self.criar_pedido(
            self.usuario,
            "Música própria",
        )
        pedido_outro = self.criar_pedido(
            self.outro_usuario,
            "Música de outra pessoa",
        )

        resposta = self.client.get(reverse("dashboard:meus_pedidos"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, pedido_proprio.musica)
        self.assertNotContains(resposta, pedido_outro.musica)

    def test_pesquisa_e_filtro_funcionam_juntos(self):
        self.criar_pedido(self.usuario, "Música alvo")
        Pedido.objects.filter(musica="Música alvo").update(
            status="aprovado"
        )
        self.criar_pedido(self.usuario, "Música alvo pendente")
        self.criar_pedido(self.usuario, "Outra música")

        resposta = self.client.get(
            reverse("dashboard:ajax_meus_pedidos"),
            {"f": "alvo", "status": "aprovado"},
        )

        self.assertContains(resposta, "Música alvo")
        self.assertNotContains(resposta, "Música alvo pendente")
        self.assertNotContains(resposta, "Outra música")

    def test_paginacao_preserva_filtro(self):
        for indice in range(7):
            pedido = self.criar_pedido(
                self.usuario,
                f"Música {indice}",
            )
            pedido.status = "aprovado"
            pedido.save(update_fields=["status"])

        resposta = self.client.get(
            reverse("dashboard:ajax_meus_pedidos"),
            {"status": "aprovado", "page": "2"},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.context["pedidos"]), 1)

    def test_ajax_lista_apenas_pedidos_do_usuario(self):
        pedido_proprio = self.criar_pedido(
            self.usuario,
            "Música própria AJAX",
        )
        pedido_outro = self.criar_pedido(
            self.outro_usuario,
            "Música de outra pessoa AJAX",
        )

        resposta = self.client.get(
            reverse("dashboard:ajax_meus_pedidos")
        )

        self.assertContains(resposta, pedido_proprio.musica)
        self.assertNotContains(resposta, pedido_outro.musica)

    def test_novo_pedido_usa_usuario_e_nome_da_conta(self):
        resposta = self.client.post(
            reverse("dashboard:meus_pedidos_novo"),
            {
                "musica": "Nova música",
                "artista": "Nova banda",
                "horario_desejado": "10:20",
                "mensagem": "",
            },
        )

        pedido = Pedido.objects.get(musica="Nova música")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.content, b"ok")
        self.assertEqual(pedido.usuario, self.usuario)
        self.assertEqual(pedido.nome, "Ana Silva")

    def test_formulario_dashboard_nao_exibe_nome(self):
        resposta = self.client.get(
            reverse("dashboard:meus_pedidos_novo")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertNotContains(resposta, 'name="nome"')

    def test_pedido_dashboard_aparece_no_gerenciamento_admin(self):
        self.client.post(
            reverse("dashboard:meus_pedidos_novo"),
            {
                "musica": "Música para administração",
                "artista": "Banda",
                "horario_desejado": "14:30",
                "mensagem": "",
            },
        )

        administrador = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )
        self.client.force_login(administrador)

        resposta = self.client.get(reverse("dashboard:pedidos"))

        self.assertContains(resposta, "Música para administração")

    def test_usuario_comum_nao_altera_status(self):
        pedido = self.criar_pedido(self.usuario, "Música pendente")

        resposta = self.client.post(
            reverse(
                "dashboard:pedidos_atualizar_status",
                args=[pedido.id, "aprovado"],
            )
        )

        pedido.refresh_from_db()

        self.assertEqual(resposta.status_code, 403)
        self.assertEqual(pedido.status, "pendente")

    def test_status_administrativo_aparece_no_acompanhamento(self):
        pedido = self.criar_pedido(self.usuario, "Música acompanhada")
        administrador = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )

        self.client.force_login(administrador)
        self.client.post(
            reverse(
                "dashboard:pedidos_atualizar_status",
                args=[pedido.id, "aprovado"],
            )
        )

        self.client.force_login(self.usuario)
        resposta = self.client.get(reverse("dashboard:meus_pedidos"))

        self.assertContains(resposta, "Aprovado")


class AdministracaoEquipeTests(TestCase):

    def setUp(self):
        self.admin = Usuario.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="senha",
        )
        self.client.force_login(self.admin)

    def test_configura_texto_da_equipe(self):
        resposta = self.client.post(
            reverse("dashboard:administracao"),
            {"texto_equipe": "Texto atualizado"},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            EquipeConfig.objects.get().texto_equipe,
            "Texto atualizado",
        )

    def test_configura_apresentacao_da_radio(self):
        resposta = self.client.post(
            reverse("dashboard:administracao"),
            {
                "secao": "apresentacao",
                "texto_apresentacao": "Primeiro parágrafo.\n\nSegundo.",
            },
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            EquipeConfig.objects.get().texto_apresentacao,
            "Primeiro parágrafo.\n\nSegundo.",
        )

    def test_limite_de_quatro_integrantes(self):
        for indice in range(4):
            MembroEquipe.objects.create(
                nome=f"Pessoa {indice}",
                cargo="Integrante",
                ordem=indice,
            )

        resposta = self.client.post(
            reverse("dashboard:membro_equipe_novo"),
            {
                "nome": "Pessoa quinta",
                "cargo": "Integrante",
            },
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(MembroEquipe.objects.count(), 4)

    def test_cadastro_e_edicao_de_integrante(self):
        resposta = self.client.post(
            reverse("dashboard:membro_equipe_novo"),
            {
                "nome": "Ana Silva",
                "cargo": "Coordenadora",
            },
        )
        membro = MembroEquipe.objects.get(nome="Ana Silva")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(membro.cargo, "Coordenadora")

        resposta = self.client.post(
            reverse(
                "dashboard:membro_equipe_editar",
                args=[membro.id],
            ),
            {
                "nome": "Ana Souza",
                "cargo": "Bolsista",
            },
        )
        membro.refresh_from_db()

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(membro.nome, "Ana Souza")
        self.assertEqual(membro.cargo, "Bolsista")

    def test_formulario_integrante_nao_exibe_ordem(self):
        resposta = self.client.get(
            reverse("dashboard:membro_equipe_novo")
        )

        self.assertContains(resposta, 'name="nome"')
        self.assertContains(resposta, 'name="cargo"')
        self.assertNotContains(resposta, 'name="ordem"')

    def test_formulario_configuracao_nao_e_modal(self):
        resposta = self.client.get(reverse("dashboard:administracao"))

        self.assertContains(
            resposta,
            'class="admin-config-form form-config-equipe"',
        )
        self.assertNotContains(
            resposta,
            'class="form-modal form-config-equipe"',
        )

    def test_detalhe_usuario_identifica_administrador(self):
        resposta = self.client.get(
            reverse(
                "usuarios:usuario_detalhar",
                args=[self.admin.id],
            )
        )

        self.assertContains(resposta, "Administrador")

    def test_navegacao_comum_exibe_meus_pedidos(self):
        resposta = self.client.get(reverse("dashboard:index"))

        self.assertContains(
            resposta,
            reverse("dashboard:meus_pedidos"),
        )
        self.assertNotContains(
            resposta,
            "justify-content-center",
        )
