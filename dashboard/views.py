from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from radio.models import (
    Apresentador,
    Programa,
    Programacao,
    Episodio,
    Sugestao,
    Pedido,
    EquipeConfig,
    MembroEquipe,
)
from radio.forms import ApresentadorModelForm
from radio.forms import ProgramaModelForm
from radio.forms import ProgramacaoModelForm
from radio.forms import EpisodioModelForm
from usuarios.forms import UsuarioChangeForm
from usuarios.models import Usuario
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.contrib import messages
from django.contrib.messages import get_messages
from django.http import JsonResponse 
import time
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlsplit
from django.http import HttpResponse
from radio.forms import ProgramacaoFormSet
from radio.forms import (
    PedidoDashboardForm,
    ProgramacaoEditFormSet,
    EquipeConfigForm,
    ApresentacaoConfigForm,
    MembroEquipeForm,
)
from dashboard.models import Atividade
from dashboard.atividades import registrar_atividade


def _filtrar_lista(request, lista, campos):
    termo = request.GET.get("f", "").strip()

    if not termo:
        return lista

    consulta = Q()
    for campo in campos:
        consulta |= Q(**{f"{campo}__icontains": termo})

    return lista.filter(consulta)


def _listar_paginada(request, lista):
    paginator = Paginator(lista, 6)
    return paginator.get_page(request.GET.get("page"))


def _url_contexto_programas(request):
    url = reverse("dashboard:programas")
    query = request.GET.urlencode()
    return f"{url}?{query}" if query else url


def _url_retorno_programas(request):
    url_retorno = request.GET.get("next")
    rota_programas = reverse("dashboard:programas")

    if (
        not url_retorno
        or not url_has_allowed_host_and_scheme(
            url_retorno,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
        or urlsplit(url_retorno).path != rota_programas
    ):
        return rota_programas

    return url_retorno


@login_required
def index(request):
    programas_mais_curtidos = list(
        Programa.objects.annotate(
            total_curtidas=Count("curtidas")
        )
        .filter(total_curtidas__gt=0)
        .order_by("-total_curtidas", "nome_programa")[:5]
    )

    if programas_mais_curtidos:
        maximo_curtidas = programas_mais_curtidos[0].total_curtidas
        for programa in programas_mais_curtidos:
            programa.percentual_curtidas = round(
                programa.total_curtidas * 100 / maximo_curtidas
            )

    total_curtidos = 0
    if not request.user.is_staff:
        total_curtidos = Programa.objects.filter(
            curtidas=request.user
        ).count()

    context = {
        "sugestao": Sugestao.objects.all,
        "programacao": Programacao.objects.all,
        "programas": Programa.objects.all,
        "total_programas": Programa.objects.count(),
        "total_episodios": Episodio.objects.count(),
        "total_programacoes": Programacao.objects.count(),
        "total_usuarios": Usuario.objects.count(),
        "total_pedidos_pendentes": Pedido.objects.filter(
            status="pendente"
        ).count(),
        "total_pedidos_aprovados": Pedido.objects.filter(
            status="aprovado"
        ).count(),
        "total_curtidas": Programa.objects.aggregate(
            total=Count("curtidas")
        )["total"],
        "total_curtidos": total_curtidos,
        "total_reproducoes": Pedido.objects.filter(
            status="executado"
        ).count(),
        "programas_mais_curtidos": programas_mais_curtidos,
        "atividades_recentes": Atividade.objects.all()[:5],
    }
    return render(request, "dashboard/index.html", context)


def ajax_mensagens(request):
    messages = get_messages(request)
    return render(request, 'dashboard/partials/_messages.html', {'messages': messages})


@login_required
@permission_required("radio.change_equipeconfig", raise_exception=True)
def administracao(request):
    config = EquipeConfig.objects.first()
    if config is None:
        config = EquipeConfig()

    if request.method == "POST":
        secao = request.POST.get("secao")
        form_class = (
            ApresentacaoConfigForm
            if secao == "apresentacao"
            else EquipeConfigForm
        )
        form = form_class(request.POST, instance=config)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                (
                    "Apresentação da Rádio atualizada com sucesso!"
                    if secao == "apresentacao"
                    else "Texto da equipe atualizado com sucesso!"
                ),
            )
            return HttpResponse("ok")

        messages.error(
            request,
            (
                "Falha ao atualizar a apresentação da Rádio!"
                if secao == "apresentacao"
                else "Falha ao atualizar o texto da equipe!"
            ),
        )
        parcial = (
            "dashboard/partials/_form_apresentacao_config.html"
            if secao == "apresentacao"
            else "dashboard/partials/_form_equipe_config.html"
        )
        return render(
            request,
            parcial,
            {
                "config_form": form,
                "secao": secao,
            },
        )
    else:
        form = EquipeConfigForm(instance=config)
        apresentacao_form = ApresentacaoConfigForm(instance=config)

    membros = MembroEquipe.objects.all()
    paginator = Paginator(membros, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "dashboard/administracao.html",
        {
            "config_form": form,
            "apresentacao_form": apresentacao_form,
            "membros": page_obj,
            "total_membros": membros.count(),
            "url_ajax": reverse("dashboard:ajax_membros_equipe"),
            "url_novo": "dashboard:membro_equipe_novo",
            "texto_botao_novo": "Adicionar integrante",
            "partial_tabela":
                "dashboard/partials/_tabela_membros_equipe.html",
            "page_obj": page_obj,
        },
    )


@login_required
@permission_required("radio.view_membroequipe", raise_exception=True)
def ajax_membros_equipe(request):
    membros = MembroEquipe.objects.all()
    paginator = Paginator(membros, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        {
            "membros": page_obj,
            "total_membros": membros.count(),
            "partial_tabela":
                "dashboard/partials/_tabela_membros_equipe.html",
            "page_obj": page_obj,
        },
    )


@login_required
@permission_required("radio.add_membroequipe", raise_exception=True)
def membro_equipe_novo(request):
    context = {
        "titulo_pagina": "Adicionar integrante",
        "url_salvar": reverse("dashboard:membro_equipe_novo"),
    }

    if request.method == "POST":
        form = MembroEquipeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Integrante cadastrado com sucesso!",
            )
            return HttpResponse("ok")

        messages.error(
            request,
            "Falha ao cadastrar integrante!",
        )
        context["form"] = form
    else:
        context["form"] = MembroEquipeForm()

    return render(
        request,
        "dashboard/partials/_form_generico.html",
        context,
    )


@login_required
@permission_required("radio.change_membroequipe", raise_exception=True)
def membro_equipe_editar(request, id_membro):
    membro = get_object_or_404(MembroEquipe, id=id_membro)
    context = {
        "titulo_pagina": "Editar integrante",
        "url_salvar": reverse(
            "dashboard:membro_equipe_editar",
            args=[membro.id],
        ),
    }

    if request.method == "POST":
        form = MembroEquipeForm(request.POST, instance=membro)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Integrante atualizado com sucesso!",
            )
            return HttpResponse("ok")

        messages.error(
            request,
            "Falha ao atualizar integrante!",
        )
        context["form"] = form
    else:
        context["form"] = MembroEquipeForm(instance=membro)

    return render(
        request,
        "dashboard/partials/_form_generico.html",
        context,
    )


@login_required
@permission_required("radio.delete_membroequipe", raise_exception=True)
def membro_equipe_remover(request, id_membro):
    membro = get_object_or_404(MembroEquipe, id=id_membro)
    context = {
        "tipo": "integrante",
        "objeto": membro.nome,
        "url_remover": reverse(
            "dashboard:membro_equipe_remover",
            args=[membro.id],
        ),
    }

    if request.method == "POST":
        membro.delete()
        messages.success(
            request,
            "Integrante removido com sucesso!",
        )
        return HttpResponse("ok")

    return render(
        request,
        "dashboard/remover.html",
        context,
    )
#apresentadores

@login_required
@permission_required("radio.view_apresentador", raise_exception=True)
def ajax_listar_apresentadores(request):

    lista = _filtrar_lista(
        request,
        Apresentador.objects.all().order_by("id"),
        ["nome"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "apresentadores": page_obj,
        "partial_tabela": "dashboard/partials/_tabela_apresentadores.html",
        "page_obj": page_obj,
    }

    return render(request,"dashboard/partials/_conteudo_lista.html",context)

@login_required
@permission_required("radio.view_apresentador", raise_exception=True)
def apresentadores(request):
    lista = _filtrar_lista(
        request,
        Apresentador.objects.all().order_by("id"),
        ["nome"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "apresentadores": page_obj,
        "titulo_pagina": "Apresentadores",
        "subtitulo_pagina": "Gerencie os apresentadores da rádio",
        "url_novo": "dashboard:apresentador_novo",
        "url_ajax": reverse("dashboard:ajax_listar_apresentadores"),
        "partial_tabela": "dashboard/partials/_tabela_apresentadores.html",
        "partial_form": "dashboard/partials/_form_generico.html",
        "texto_botao_novo": "Adicionar Apresentador",
        "page_obj": page_obj,
    }
    return render(request, "dashboard/listar.html", context)


@login_required
@permission_required("radio.add_apresentador", raise_exception=True)
def apresentador_novo(request):
    partial_form = "dashboard/partials/_form_generico.html"
    context = {
        "titulo_pagina": "Adicionar apresentador",
        "url_cancelar": "dashboard:apresentadores",
        "url_salvar": reverse("dashboard:apresentador_novo"),
    }

    if request.method == "POST":
        form = ApresentadorModelForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Apresentador registrado com sucesso!")
            return HttpResponse("ok")
        else:
            messages.error(request, "Falha ao registrar apresentador!")
            context["form"] = form
    else:
        context["form"] = ApresentadorModelForm()

    return render(request, partial_form, context)


@login_required
@permission_required("radio.change_apresentador", raise_exception=True)
def apresentador_editar(request, id_apresentador):
    apresentador = get_object_or_404(Apresentador, id=id_apresentador)
    partial_form = "dashboard/partials/_form_generico.html"

    context = {
        "apresentador": apresentador,
        "titulo_pagina": "Editar apresentador",
        "url_cancelar": "dashboard:apresentadores",
        "partial_form": "dashboard/partials/_form_generico.html",
        "url_salvar": reverse(
            "dashboard:apresentador_editar",
            args=[apresentador.id]
        ),
    }

    if request.method == "POST":
        form = ApresentadorModelForm(
            request.POST,
            request.FILES,
            instance=apresentador
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Apresentador alterado com sucesso!")
            return HttpResponse("ok")
        else:
            messages.error(request, "Falha ao alterar apresentador!")
    else:
        context["form"] = ApresentadorModelForm(instance=apresentador)

    return render(request, partial_form, context)


@login_required
@permission_required("radio.delete_apresentador", raise_exception=True)
def apresentador_remover(request, id_apresentador):
    apresentador = get_object_or_404(Apresentador, id=id_apresentador)
    partial_remover = "dashboard/remover.html"
    context = {
        "tipo": "apresentador",
        "objeto": apresentador.nome,
        "url_remover": reverse(
            "dashboard:apresentador_remover",
            args=[apresentador.id]
        ),
    }

    if request.method == "POST":
        apresentador.delete()
        messages.success(request, "Apresentador removido com sucesso!")
        return HttpResponse("ok")
    return render(
        request,
        partial_remover,
        context
    )
    
    
@login_required
@permission_required("radio.view_apresentador", raise_exception=True)
def apresentador_detalhar(request, id_apresentador):
    apresentador = get_object_or_404(Apresentador, id=id_apresentador)
    partial_detalhe = (
        "dashboard/partials/_detalhar_apresentador.html"
    )
    context = {
        "apresentador": apresentador,
        "titulo_pagina": "Apresentador",
        "url_cancelar": "dashboard:apresentadores",
    }
    return render(
        request,
        partial_detalhe,
        context
    )



# programas

@login_required
@permission_required("radio.view_programa", raise_exception=True)
def ajax_listar_programas(request):

    lista = _filtrar_lista(
        request,
        Programa.objects.all().order_by("id"),
        ["nome_programa", "apresentador_programa__nome"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "partial_tabela": "dashboard/partials/_tabela_programas.html",
        "programas": page_obj,
        "page_obj": page_obj,
        "url_contexto_programas":
            _url_contexto_programas(request),
    }

    return render(request, "dashboard/partials/_conteudo_lista.html", context)

@login_required
@permission_required("radio.view_programas", raise_exception=True)
def programas(request):
    filtro = request.GET.get("f")

    programas_filtrados = Programa.objects.select_related(
        "apresentador_programa"
    ).all()

    if filtro:
        programas_filtrados = (
            programas_filtrados.filter(
                nome_programa__icontains=filtro
            ) |
            programas_filtrados.filter(
                apresentador_programa__nome__icontains=filtro
            )
        )

    programas_filtrados = programas_filtrados.order_by("nome_programa")

    paginator = Paginator(programas_filtrados, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "programas": page_obj,
        "titulo_pagina": "Programas",
        "subtitulo_pagina": "Gerencie os programas da rádio",
        "url_novo": "dashboard:programa_novo",
        "url_ajax": reverse("dashboard:ajax_listar_programas"),
        "partial_tabela": "dashboard/partials/_tabela_programas.html",
        "texto_botao_novo": "Adicionar Programa",
        "page_obj": page_obj,
        "filtro": filtro,
        "url_contexto_programas":
            _url_contexto_programas(request),
    }

    return render(request, "dashboard/listar.html", context)

@login_required
@permission_required("radio.add_programa", raise_exception=True)
def programa_novo(request):
    partial_form = "dashboard/partials/_form_generico.html"
    context = { 
        "titulo_pagina": "Adicionar programa",
        "url_cancelar": "dashboard:programas",
        "url_salvar": reverse("dashboard:programa_novo")
    }
    if request.method == "POST":
        form = ProgramaModelForm(request.POST,request.FILES)
        if form.is_valid():
            programa = form.save()
            registrar_atividade(
                "programa_cadastrado",
                programa.nome_programa,
            )
            messages.success(request, "Programa registrado com sucesso!")
            return HttpResponse("ok")
        else:
            messages.error(request, "Falha ao registrar Programa!")
            context["form"] = form
    else:
        context["form"] = ProgramaModelForm()
    return render(request, partial_form, context)


@login_required
@permission_required("radio.change_programa", raise_exception=True)
def programa_editar(request, id_programa):
    programa = get_object_or_404(Programa, id=id_programa)
    partial_form = "dashboard/partials/_form_generico.html"
    context = {
        "programa": programa,
        "titulo_pagina": "Editar programa",
        "url_cancelar": "dashboard:programas",
        "url_salvar": reverse(
        "dashboard:programa_editar",
        args=[programa.id]
    ),
    }
    if request.method == "POST":
        form = ProgramaModelForm(request.POST,request.FILES, instance=context["programa"])
        if form.is_valid():
            programa = form.save()
            registrar_atividade(
                "programa_atualizado",
                programa.nome_programa,
            )
            messages.success(request, "Programa alterado com sucesso!")
            return HttpResponse("ok")
        else:
            messages.error(request, "Falha ao alterar programa!")
    else:
        context["form"] = ProgramaModelForm(instance=context["programa"])
    return render(request, partial_form, context)

@login_required
@permission_required("radio.delete_programa", raise_exception=True)
def programa_remover(request, id_programa):
    partial_remover = "dashboard/remover.html"
    programa = get_object_or_404(Programa, id=id_programa)
    context = {
        "url_remover": reverse(
            "dashboard:programa_remover",
            args=[programa.id]
        ),
        "tipo": "programa",  
        "objeto": programa.nome_programa, 
    }
    if request.method == "POST":
        nome_programa = programa.nome_programa
        programa.delete()
        registrar_atividade(
            "conteudo_excluido",
            nome_programa,
            "programa",
        )
        messages.success(request, "Programa removido com sucesso!")
        return HttpResponse("ok")
    return render(request, partial_remover, context)
    
@login_required
@permission_required("radio.view_programa", raise_exception=True)
def programa_detalhar(request, id_programa):
    programa = get_object_or_404(Programa, id=id_programa)
    partial_detalhe = (
    "dashboard/partials/_detalhar_programa.html"
)
    context = {
        'programa': programa,
        "titulo_pagina": "Programas",
        "url_cancelar": "dashboard:programas",
    }
    return render(request, partial_detalhe, context)




# Programacao

@login_required
@permission_required(
    "radio.view_programacao",
    raise_exception=True
)
def ajax_listar_programacoes(request):

    lista = (
        Programacao.objects
        .select_related("programa")
        .order_by(
            "programa__nome_programa",
            "dia",
            "horario"
        )
    )

    programacoes_agrupadas = {}

    for item in lista:

        programa_id = item.programa.id

        if programa_id not in programacoes_agrupadas:

            programacoes_agrupadas[programa_id] = {
                "id": item.id,
                "programa": item.programa,
                "dias": [],
                "horarios": [],
            }

        grupo = programacoes_agrupadas[programa_id]

        # DIA
        dia = {
            "valor": item.dia,
            "nome": item.get_dia_display(),
        }

        if dia not in grupo["dias"]:
            grupo["dias"].append(dia)

        # HORÁRIO
        horario = {
            "valor": item.horario,
            "nome": item.get_horario_display(),
        }

        if horario not in grupo["horarios"]:
            grupo["horarios"].append(horario)

    lista = list(programacoes_agrupadas.values())

    paginator = Paginator(lista, 6)

    pagina_atual = request.GET.get("page")

    page_obj = paginator.get_page(pagina_atual)

    context = {
        "programacao": page_obj,
        "partial_tabela": (
            "dashboard/partials/_tabela_programacoes.html"
        ),
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )

@login_required
@permission_required(
    "radio.view_programacao",
    raise_exception=True
)
def programacao(request):

    lista = (
        Programacao.objects
        .select_related("programa")
        .order_by(
            "programa__nome_programa",
            "dia",
            "horario"
        )
    )

    programacoes_agrupadas = {}

    for item in lista:

        programa_id = item.programa.id

        if programa_id not in programacoes_agrupadas:

            programacoes_agrupadas[programa_id] = {
                "id": item.id,
                "programa": item.programa,
                "dias": [],
                "horarios": [],
            }

        grupo = programacoes_agrupadas[programa_id]

        # DIA
        dia = {
            "valor": item.dia,
            "nome": item.get_dia_display(),
        }

        if dia not in grupo["dias"]:
            grupo["dias"].append(dia)

        # HORÁRIO
        horario = {
            "valor": item.horario,
            "nome": item.get_horario_display(),
        }

        if horario not in grupo["horarios"]:
            grupo["horarios"].append(horario)

    lista = list(programacoes_agrupadas.values())

    paginator = Paginator(lista, 6)

    pagina_atual = request.GET.get("page")

    page_obj = paginator.get_page(pagina_atual)

    context = {
        "programacao": page_obj,
        "titulo_pagina": "Programação",
        "subtitulo_pagina": "Gerencie a programação da rádio",
        "url_novo": "dashboard:programacao_novo",
        "url_ajax": reverse(
            "dashboard:ajax_listar_programacoes"
        ),
        "partial_tabela": (
            "dashboard/partials/_tabela_programacoes.html"
        ),
        "texto_botao_novo": "Adicionar Programação",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )

@login_required
@permission_required(
    "radio.add_programacao",
    raise_exception=True
)
def programacao_novo(request):

    partial_form = "dashboard/partials/_form_programacao.html"

    context = {
        "titulo_pagina": "Adicionar Programação",
        "url_cancelar": "dashboard:programacao",
        "url_salvar": reverse(
            "dashboard:programacao_novo"
        ),
    }

    if request.method == "POST":

        formset = ProgramacaoFormSet(request.POST)

        if formset.is_valid():

            conflitos = []

            for form in formset:

                programa = form.cleaned_data.get("programa")
                dias = form.cleaned_data.get("dias")
                horarios = form.cleaned_data.get("horarios")

                if not programa or not dias or not horarios:
                    continue

                for dia in dias:

                    for horario in horarios:

                        existe = Programacao.objects.filter(
                            dia=dia,
                            horario=horario
                        ).exists()

                        if existe:

                            dia_nome = dict(
                                Programacao.DIAS_SEMANA
                            ).get(dia)

                            horario_nome = dict(
                                Programacao.HORARIO
                            ).get(horario)

                            conflitos.append(
                                f"{dia_nome} - {horario_nome}"
                            )

            if conflitos:

                formset.non_form_errors().data.extend(
                    [
                        "Os seguintes horários já estão ocupados: "
                        + ", ".join(conflitos)
                    ]
                )

                context["formset"] = formset

                return render(
                    request,
                    partial_form,
                    context
                )

            # Só chega aqui se não houver conflito

            for form in formset:

                if form.cleaned_data:

                    form.save()

            messages.success(
                request,
                "Programação registrada com sucesso!"
            )

            return HttpResponse("ok")

        context["formset"] = formset

        return render(
            request,
            partial_form,
            context
        )

    formset = ProgramacaoFormSet()

    context["formset"] = formset

    return render(
        request,
        partial_form,
        context
    )
@login_required
@permission_required(
    "radio.change_programacao",
    raise_exception=True
)
def programacao_editar(request, id_item):

    partial_form = "dashboard/partials/_form_programacao.html"

    programacao = get_object_or_404(
        Programacao,
        id=id_item
    )

    programa_original = programacao.programa

    context = {
        "titulo_pagina": "Editar Programação",
        "url_cancelar": "dashboard:programacao",
        "url_salvar": reverse(
            "dashboard:programacao_editar",
            args=[programacao.id]
        ),
        "modo_edicao": True,
    }

    # Todas as programações pertencentes ao programa
    programacoes = Programacao.objects.filter(
        programa=programa_original
    )

    if request.method == "POST":

        formset = ProgramacaoEditFormSet(
            request.POST
        )

        if formset.is_valid():

            # -----------------------------------------
            # Verifica conflito com OUTROS programas
            # -----------------------------------------

            conflitos = []

            for form in formset:

                if not form.cleaned_data:
                    continue

                programa = form.cleaned_data.get("programa")
                dias = form.cleaned_data.get("dias")
                horarios = form.cleaned_data.get("horarios")

                if not programa or not dias or not horarios:
                    continue

                for dia in dias:

                    for horario in horarios:

                        conflito = Programacao.objects.filter(
                            dia=dia,
                            horario=horario
                        ).exclude(
                            programa=programa_original
                        )

                        if conflito.exists():

                            dia_nome = dict(
                                Programacao.DIAS_SEMANA
                            ).get(dia)

                            horario_nome = dict(
                                Programacao.HORARIO
                            ).get(horario)

                            conflitos.append(
                                f"{dia_nome} - {horario_nome}"
                            )

            if conflitos:

                formset.non_form_errors().data.append(
                    "Os seguintes horários já estão ocupados: "
                    + ", ".join(conflitos)
                )

                context["formset"] = formset

                return render(
                    request,
                    partial_form,
                    context
                )

            # -----------------------------------------
            # Tudo certo → remove programação antiga
            # -----------------------------------------

            Programacao.objects.filter(
                programa=programa_original
            ).delete()

            # -----------------------------------------
            # Cria as novas programações
            # -----------------------------------------

            for form in formset:

                if not form.cleaned_data:
                    continue

                programa = form.cleaned_data.get("programa")
                dias = form.cleaned_data.get("dias")
                horarios = form.cleaned_data.get("horarios")

                if not programa or not dias or not horarios:
                    continue

                for dia in dias:

                    for horario in horarios:

                        Programacao.objects.create(
                            programa=programa,
                            dia=dia,
                            horario=horario
                        )

            messages.success(
                request,
                "Programação alterada com sucesso!"
            )

            return HttpResponse("ok")

        context["formset"] = formset

        return render(
            request,
            partial_form,
            context
        )

    # -----------------------------------------
    # GET
    # -----------------------------------------

    dias_existentes = list(
        programacoes
        .values_list("dia", flat=True)
        .distinct()
    )

    horarios_existentes = list(
        programacoes
        .values_list("horario", flat=True)
        .distinct()
    )

    formset = ProgramacaoEditFormSet(
        initial=[
            {
                "programa": programa_original,
                "dias": dias_existentes,
                "horarios": horarios_existentes,
            }
        ]
    )

    context["formset"] = formset

    return render(
        request,
        partial_form,
        context
    )
@login_required
@permission_required("radio.delete_programacao", raise_exception=True)
def programacao_remover(request, id_item):

    partial_remover = "dashboard/remover.html"

    programacao = get_object_or_404(
        Programacao,
        id=id_item
    )

    context = {
        "tipo": "programação",
        "objeto": (
            f"{programacao.programa} - "
            f"{programacao.dia} - "
            f"{programacao.horario}"
        ),
        "url_remover": reverse(
            "dashboard:programacao_remover",
            args=[programacao.id]
        ),
    }

    if request.method == "POST":

        programacao.delete()

        messages.success(
            request,
            "Programação removida com sucesso!"
        )

        return HttpResponse("ok")

    return render(
        request,
        partial_remover,
        context
    )


# episodios 

@login_required
@permission_required("radio.view_episodio", raise_exception=True)
def ajax_listar_episodios(request):

    lista = _filtrar_lista(
        request,
        Episodio.objects.select_related("programa").all().order_by("id"),
        ["titulo", "programa__nome_programa"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "episodios": page_obj,
        "partial_tabela": "dashboard/partials/_tabela_episodios.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )


@login_required
@permission_required("radio.view_episodio", raise_exception=True)
def episodios(request):
    filtro = request.GET.get("f")

    episodios_filtrados = Episodio.objects.select_related(
        "programa"
    ).all()

    if filtro:
        episodios_filtrados = (
            episodios_filtrados.filter(
                titulo__icontains=filtro
            )
        )

    episodios_filtrados = episodios_filtrados.order_by("titulo")

    lista = Episodio.objects.all().order_by("id")

    paginator = Paginator(episodios_filtrados, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "episodios": page_obj,
        "titulo_pagina": "Episódios",
        "subtitulo_pagina": "Gerencie os episódios da rádio",
        "url_ajax": reverse(
            "dashboard:ajax_listar_episodios"
        ),
        "partial_tabela": (
            "dashboard/partials/_tabela_episodios.html"
        ),
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )


@login_required
@permission_required("radio.add_episodio", raise_exception=True)
def episodio_novo(request, id_programa):

    partial_form = "dashboard/partials/_form_generico.html"

    programa = get_object_or_404(
        Programa,
        id=id_programa
    )

    context = {
        "programa": programa,
        "titulo_pagina": "Adicionar Episódio",
        "url_cancelar": "dashboard:episodios",
        "url_salvar": reverse(
            "dashboard:episodio_novo",
            args=[programa.id]
        ),
    }

    if request.method == "POST":

        form = EpisodioModelForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            episodio = form.save(commit=False)
            episodio.programa = programa
            episodio.save()
            registrar_atividade(
                "episodio_cadastrado",
                episodio.titulo,
            )

            messages.success(
                request,
                "Episódio registrado com sucesso!"
            )

            return HttpResponse("ok")

        messages.error(
            request,
            "Falha ao registrar episódio!"
        )

        context["form"] = form

    else:
        context["form"] = EpisodioModelForm()

    return render(
        request,
        partial_form,
        context
    )


@login_required
@permission_required("radio.change_episodio", raise_exception=True)
def episodio_editar(request, id_item):

    partial_form = "dashboard/partials/_form_generico.html"

    episodio = get_object_or_404(
        Episodio,
        id=id_item
    )

    context = {
        "episodio": episodio,
        "titulo_pagina": "Editar Episódio",
        "url_cancelar": "dashboard:episodios",
        "url_salvar": reverse(
            "dashboard:episodio_editar",
            args=[episodio.id]
        ),
    }

    if request.method == "POST":

        form = EpisodioModelForm(
            request.POST,
            request.FILES,
            instance=episodio
        )

        if form.is_valid():

            episodio = form.save()
            registrar_atividade(
                "episodio_atualizado",
                episodio.titulo,
            )

            messages.success(
                request,
                "Episódio alterado com sucesso!"
            )

            return HttpResponse("ok")

        messages.error(
            request,
            "Falha ao alterar episódio!"
        )

        context["form"] = form

    else:

        context["form"] = EpisodioModelForm(
            instance=episodio
        )

    return render(
        request,
        partial_form,
        context
    )


@login_required
@permission_required("radio.delete_episodio", raise_exception=True)
def episodio_remover(request, id_item):

    partial_remover = "dashboard/remover.html"

    episodio = get_object_or_404(
        Episodio,
        id=id_item
    )

    context = {
        "tipo": "episódio",
        "objeto": episodio.titulo,
        "url_remover": reverse(
            "dashboard:episodio_remover",
            args=[episodio.id]
        ),
    }

    if request.method == "POST":

        titulo_episodio = episodio.titulo
        episodio.delete()
        registrar_atividade(
            "conteudo_excluido",
            titulo_episodio,
            "episódio",
        )

        messages.success(
            request,
            "Episódio removido com sucesso!"
        )

        return HttpResponse("ok")

    return render(
        request,
        partial_remover,
        context
    )


@login_required
@permission_required("radio.view_episodio", raise_exception=True)
def detalhar_episodio(request, id_programa):

    programa = get_object_or_404(
        Programa,
        id=id_programa
    )

    episodios = Episodio.objects.filter(
        programa=programa
    ).order_by("-id")

    paginator = Paginator(episodios, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "episodios": page_obj,
        "programa": programa,
        "titulo_pagina":
            f"Episódios - {programa.nome_programa}",
        "subtitulo_pagina":
            "Gerencie os episódios deste programa",
        "partial_tabela":
            "dashboard/partials/_detalhar_episodio.html",
        "url_ajax": reverse(
            "dashboard:ajax_listar_episodios_programa",
            args=[programa.id]
        ),
        "page_obj": page_obj,
        "url_voltar": _url_retorno_programas(request),
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )


@login_required
@permission_required("radio.view_episodio", raise_exception=True)
def ajax_listar_episodios_programa(request, id_programa):

    programa = get_object_or_404(
        Programa,
        id=id_programa
    )

    episodios = Episodio.objects.filter(
        programa=programa
    ).order_by("-id")

    paginator = Paginator(episodios, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "episodios": page_obj,
        "page_obj": page_obj,
        "url_voltar": _url_retorno_programas(request),
        "partial_tabela":
            "dashboard/partials/_detalhar_episodio.html",
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )


# curtidos

@login_required
def ajax_listar_curtidos(request):

    lista = Programa.objects.filter(
        curtidas=request.user
    )

    paginator = Paginator(lista, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "curtidos": page_obj,
        "partial_tabela":
            "dashboard/partials/_tabela_curtidos.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )


def _pedidos_usuario_paginados(request):
    lista = Pedido.objects.filter(
        usuario=request.user
    ).order_by("-data_pedido")
    termo = request.GET.get("f", "").strip()
    status = request.GET.get("status")

    if termo:
        lista = lista.filter(
            Q(nome__icontains=termo)
            | Q(musica__icontains=termo)
            | Q(artista__icontains=termo)
        )

    if status in dict(Pedido.STATUS):
        lista = lista.filter(status=status)

    paginator = Paginator(lista, 6)
    pagina_atual = request.GET.get("page")
    return paginator.get_page(pagina_atual)


@login_required
def ajax_meus_pedidos(request):
    page_obj = _pedidos_usuario_paginados(request)

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        {
            "pedidos": page_obj,
            "partial_tabela":
                "dashboard/partials/_tabela_meus_pedidos.html",
            "page_obj": page_obj,
        },
    )


@login_required
def meus_pedidos(request):
    page_obj = _pedidos_usuario_paginados(request)

    return render(
        request,
        "dashboard/listar.html",
        {
            "pedidos": page_obj,
            "titulo_pagina": "Meus Pedidos",
            "subtitulo_pagina":
                "Acompanhe suas solicitações de músicas",
            "url_ajax": reverse("dashboard:ajax_meus_pedidos"),
            "url_novo": "dashboard:meus_pedidos_novo",
            "texto_botao_novo": "Novo pedido",
            "partial_tabela":
                "dashboard/partials/_tabela_meus_pedidos.html",
            "page_obj": page_obj,
        },
    )


@login_required
def meus_pedidos_novo(request):
    context = {
        "titulo_pagina": "Novo pedido",
        "url_salvar": reverse("dashboard:meus_pedidos_novo"),
    }

    if request.method == "POST":
        form = PedidoDashboardForm(
            request.POST,
            usuario=request.user,
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Pedido de música registrado com sucesso!",
            )
            return HttpResponse("ok")

        messages.error(
            request,
            "Falha ao registrar pedido de música!",
        )
        context["form"] = form
    else:
        context["form"] = PedidoDashboardForm(
            usuario=request.user,
        )

    return render(
        request,
        "dashboard/partials/_form_generico.html",
        context,
    )


@login_required
def meus_pedidos_remover(request, id_pedido):
    pedido = get_object_or_404(
        Pedido,
        id=id_pedido,
        usuario=request.user,
    )
    context = {
        "tipo": "pedido",
        "objeto": pedido.musica,
        "url_remover": reverse(
            "dashboard:meus_pedidos_remover",
            args=[pedido.id],
        ),
    }

    if request.method == "POST":
        pedido.delete()
        messages.success(
            request,
            "Pedido removido com sucesso!",
        )
        return HttpResponse("ok")

    return render(
        request,
        "dashboard/remover.html",
        context,
    )


@login_required
def meus_curtidos(request):

    lista = Programa.objects.filter(
        curtidas=request.user
    )

    paginator = Paginator(lista, 6)
    pagina_atual = request.GET.get("page")
    page_obj = paginator.get_page(pagina_atual)

    context = {
        "curtidos": page_obj,
        "titulo_pagina": "Meus Curtidos",
        "subtitulo_pagina":
            "Programas curtidos por você",
        "url_ajax": reverse(
            "dashboard:ajax_listar_curtidos"
        ),
        "partial_tabela":
            "dashboard/partials/_tabela_curtidos.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )

# sugestões

@login_required
@permission_required("radio.view_sugestao",raise_exception=True)
def ajax_listar_sugestoes(request):

    lista = _filtrar_lista(
        request,
        Sugestao.objects.all().order_by("id"),
        ["nome", "comentario"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "sugestao": page_obj,
        "partial_tabela":
            "dashboard/partials/_tabela_sugestoes.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )


@login_required
@permission_required("radio.view_sugestao",raise_exception=True)
def view_sugestoes(request):

    lista = _filtrar_lista(
        request,
        Sugestao.objects.all().order_by("id"),
        ["nome", "comentario"],
    )
    page_obj = _listar_paginada(request, lista)

    context = {
        "sugestao": page_obj,
        "titulo_pagina": "Sugestões",
        "subtitulo_pagina":
            "Sugestões enviadas pelos usuários",
        "url_ajax": reverse(
            "dashboard:ajax_listar_sugestoes"
        ),
        "partial_tabela":
            "dashboard/partials/_tabela_sugestoes.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )


@login_required
@permission_required("radio.delete_sugestao",raise_exception=True)
def sugestoes_remover(request, id_item):

    partial_remover = "dashboard/remover.html"

    sugestao = get_object_or_404(
        Sugestao,
        id=id_item
    )

    context = {
        "tipo": "sugestão",
        "objeto": str(sugestao),
        "url_remover": reverse(
            "dashboard:sugestoes_remover",
            args=[sugestao.id]
        ),
    }

    if request.method == "POST":

        sugestao.delete()

        messages.success(
            request,
            "Sugestão removida com sucesso!"
        )

        return HttpResponse("ok")

    return render(
        request,
        partial_remover,
        context
    )

# pedidos
@login_required
@permission_required("radio.view_pedido",raise_exception=True)
def ajax_listar_pedidos(request):

    lista = Pedido.objects.all().order_by("-id")
    lista = _filtrar_lista(
        request,
        lista,
        ["nome", "musica", "artista"],
    )
    status = request.GET.get("status")

    if status in dict(Pedido.STATUS):
        lista = lista.filter(status=status)

    page_obj = _listar_paginada(request, lista)

    context = {
        "pedidos": page_obj,
        "partial_tabela":
            "dashboard/partials/_tabela_pedidos.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/partials/_conteudo_lista.html",
        context
    )


@login_required
@permission_required("radio.view_pedido",raise_exception=True)
def view_pedidos(request):

    lista = _filtrar_lista(
        request,
        Pedido.objects.all().order_by("-id"),
        ["nome", "musica", "artista"],
    )
    status = request.GET.get("status")
    if status in dict(Pedido.STATUS):
        lista = lista.filter(status=status)
    page_obj = _listar_paginada(request, lista)

    context = {
        "pedidos": page_obj,
        "titulo_pagina": "Pedidos",
        "subtitulo_pagina":
            "Pedidos enviados pelos ouvintes",
        "url_ajax": reverse(
            "dashboard:ajax_listar_pedidos"
        ),
        "partial_tabela":
            "dashboard/partials/_tabela_pedidos.html",
        "page_obj": page_obj,
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )


@login_required
@permission_required("radio.view_pedido", raise_exception=True)
def pedido_detalhar(request, id_item):
    pedido = get_object_or_404(Pedido, id=id_item)

    return render(
        request,
        "dashboard/partials/_detalhar_pedido.html",
        {"pedido": pedido},
    )


@login_required
@permission_required("radio.change_pedido", raise_exception=True)
def pedidos_atualizar_status(request, id_item, novo_status):
    if request.method != "POST":
        return JsonResponse(
            {"ok": False, "erro": "Método não permitido."},
            status=405,
        )

    pedido = get_object_or_404(Pedido, id=id_item)
    transicoes = {
        "pendente": {"aprovado", "recusado"},
        "aprovado": {"executado"},
    }

    if novo_status not in transicoes.get(pedido.status, set()):
        return JsonResponse(
            {"ok": False, "erro": "Mudança de status inválida."},
            status=400,
        )

    pedido.status = novo_status
    pedido.save(update_fields=["status"])

    atividades = {
        "aprovado": "pedido_aprovado",
        "recusado": "pedido_recusado",
        "executado": "pedido_executado",
    }
    registrar_atividade(atividades[pedido.status], pedido.musica)

    classes = {
        "pendente": "status-pendente",
        "aprovado": "status-aprovado",
        "recusado": "status-recusado",
        "executado": "status-executado",
    }

    return JsonResponse({
        "ok": True,
        "status": pedido.status,
        "status_label": pedido.get_status_display(),
        "status_class": classes[pedido.status],
    })


@login_required
@permission_required("radio.delete_pedido",raise_exception=True)
def pedidos_remover(request, id_item):

    partial_remover = "dashboard/remover.html"

    pedido = get_object_or_404(
        Pedido,
        id=id_item
    )

    context = {
        "tipo": "pedido",
        "objeto": str(pedido),
        "url_remover": reverse(
            "dashboard:pedidos_remover",
            args=[pedido.id]
        ),
    }

    if request.method == "POST":

        musica = pedido.musica
        pedido.delete()
        registrar_atividade(
            "conteudo_excluido",
            musica,
            "pedido",
        )

        messages.success(
            request,
            "Pedido removido com sucesso!"
        )

        return HttpResponse("ok")

    return render(
        request,
        partial_remover,
        context
    )

#perfil

@login_required
def perfil(request):

    context = {
        "titulo_pagina": "Meu Perfil",
        "subtitulo_pagina":
            "Gerencie suas informações",
        "partial_tabela":
            "dashboard/partials/_tabela_perfil.html",
    }

    return render(
        request,
        "dashboard/listar.html",
        context
    )

@login_required
def editar_perfil(request):

    context = {
        "titulo_pagina": "Editar Perfil",
        "url_cancelar": "dashboard:perfil",
        "partial_form": "dashboard/partials/_form_perfil.html",
    }

    if request.method == "POST":

        form = UsuarioChangeForm(
            request.POST,
            request.FILES,
            instance=request.user
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Perfil atualizado com sucesso!"
            )

            return redirect("dashboard:perfil")

        messages.error(
            request,
            "Falha ao atualizar perfil!"
        )

    else:

        form = UsuarioChangeForm(
            instance=request.user
        )

    context["form"] = form

    return render(
        request,
        "dashboard/editar.html",
        context
    )
