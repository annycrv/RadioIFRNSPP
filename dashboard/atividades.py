from .models import Atividade


def registrar_atividade(tipo, conteudo, conteudo_tipo=""):
    Atividade.objects.create(
        tipo=tipo,
        conteudo=conteudo,
        conteudo_tipo=conteudo_tipo,
    )
