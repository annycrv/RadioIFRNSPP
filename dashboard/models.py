from django.db import models


class Atividade(models.Model):

    TIPOS = [
        ("programa_cadastrado", "Programa cadastrado"),
        ("programa_atualizado", "Programa atualizado"),
        ("episodio_cadastrado", "Episódio cadastrado"),
        ("episodio_atualizado", "Episódio atualizado"),
        ("pedido_aprovado", "Pedido aprovado"),
        ("pedido_recusado", "Pedido recusado"),
        ("pedido_executado", "Pedido executado"),
        ("usuario_cadastrado", "Usuário cadastrado"),
        ("conteudo_excluido", "Conteúdo excluído"),
    ]

    tipo = models.CharField(max_length=30, choices=TIPOS)
    conteudo_tipo = models.CharField(max_length=30, blank=True)
    conteudo = models.CharField(max_length=500)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.conteudo}"
