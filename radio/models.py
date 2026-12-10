from django.db import models
from django.core.exceptions import ValidationError
from usuarios.models import Usuario

class Sugestao(models.Model):
    nome = models.CharField("Seu nome",max_length=50)
    comentario = models.TextField("Quais os programas você gostaria de encontrar na nossa rádio?")

    class Meta:
        verbose_name_plural = "Sugestões"

    def __str__ (self):
            return self.nome

class Apresentador(models.Model):
    nome = models.CharField(max_length=100)
    foto = models.ImageField(upload_to='apresentadores/',blank=True, null=True)
    descricao = models.CharField(max_length=1000)

    class Meta:
        verbose_name_plural = "Apresentadores"

    def __str__(self):
        return self.nome


class Programa(models.Model):
    banner_programa = models.ImageField("Banner do programa",upload_to="img_programa/", blank=True, null=True)
    nome_programa = models.CharField("Nome do programa",max_length=100)
    descricao_programa = models.CharField("Descrição do programa",max_length=1000)
    apresentador_programa = models.ForeignKey(Apresentador, on_delete=models.SET_NULL, null=True, related_name='programas')
    curtidas = models.ManyToManyField(Usuario, related_name="curtidas", blank=True)


    class Meta:
        verbose_name_plural = "programas"

    def __str__ (self):
        return self.nome_programa
    

class Episodio(models.Model):
    banner_episodio = models.ImageField("Banner do episodio",upload_to="img_episodio/", blank=True, null=True)
    programa = models.ForeignKey(Programa, on_delete=models.CASCADE, related_name="episodios")
    titulo = models.CharField(max_length=200)
    descricao = models.TextField()
    audio = models.URLField(blank=True,null=True)
    data_publicacao = models.DateField(auto_now_add=True)
    apresentador = models.ForeignKey(Apresentador,on_delete=models.SET_NULL,null=True,blank=True,related_name="episodios")


    class Meta:
        verbose_name_plural = "Episodios"

    def __str__(self):
        return f"{self.programa.nome_programa} - {self.titulo}"

class Programacao(models.Model):
    DIAS_SEMANA = [
        ('segunda', 'Seg'),
        ('terca', 'Ter'),
        ('quarta', 'Qua'),
        ('quinta', 'Qui'),
        ('sexta', 'Sex'),
    ]

    HORARIO = [
        ('08:30','08:30 - 08:50'),
        ('10:20','10:20 - 10:30'),
        ('14:30','14:30 - 14:50'),
        ('16:20','16:20 - 16:30'),
    ]

    programa = models.ForeignKey(Programa, on_delete=models.CASCADE)
    dia = models.CharField(max_length=10, choices=DIAS_SEMANA)
    horario = models.CharField(choices=HORARIO, max_length=20)
    
    class Meta:
        verbose_name_plural = "programação"

    constraints = [
            models.UniqueConstraint(
                fields=['dia', 'horario'],
                name='unico_programa_por_dia_horario'
            )
        ]
    
    def __str__ (self):
        return self.programa.nome_programa
    

class Pedido(models.Model):

    STATUS = [
        ('pendente', 'Pendente'),
        ('aprovado', 'Aprovado'),
        ('recusado', 'Recusado'),
        ('executado', 'Executado'),
    ]

    HORARIO = [
        ('08:30','08:30 - 08:50'),
        ('10:20','10:20 - 10:30'),
        ('14:30','14:30 - 14:50'),
        ('16:20','16:20 - 16:30'),
    ]

    nome = models.CharField("Seu nome",max_length=1000)
    musica = models.CharField("O que você gostaria de ouvir hoje?",max_length=1000)
    artista = models.CharField("Qual o nome do(a) artista ou banda dessa música?",max_length=1000)
    horario_desejado = models.CharField("Qual o horário desejado?", max_length=5, choices=HORARIO)
    mensagem = models.TextField("Observações (opcional)",blank=True, null=True)
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pedidos",
    )
    data_pedido = models.DateTimeField(
        "Data do pedido",
        auto_now_add=True,
    )
    status = models.CharField(
        "Situação",
        max_length=10,
        choices=STATUS,
        default='pendente',
    )

    class Meta:
        verbose_name_plural = "Pedidos"

    def __str__ (self):
        return self.musica


APRESENTACAO_PADRAO = (
    "A Rádio IFRN SPP nasceu do desejo de criar um espaço onde estudantes, "
    "professores e a comunidade pudessem se conectar através da comunicação "
    "e da cultura.\n\n"
    "Desde sua fundação, a rádio tem sido um laboratório vivo de aprendizado, "
    "onde alunos desenvolvem habilidades em comunicação, produção de conteúdo "
    "e trabalho em equipe.\n\n"
    "Hoje, somos referência em rádio escolar, levando informação, entretenimento "
    "e cultura para toda a comunidade do campus."
)


class EquipeConfig(models.Model):
    texto_equipe = models.TextField(
        "Texto da equipe",
        default=(
            "Uma equipe formada por estudantes e professores apaixonados "
            "por comunicação."
        ),
    )
    texto_apresentacao = models.TextField(
        "Apresentação da Rádio",
        default=APRESENTACAO_PADRAO,
    )

    class Meta:
        verbose_name = "Configuração da equipe"
        verbose_name_plural = "Configuração da equipe"

    def __str__(self):
        return "Configuração da equipe"


class MembroEquipe(models.Model):
    nome = models.CharField("Nome", max_length=100)
    cargo = models.CharField("Cargo", max_length=100)
    ordem = models.PositiveIntegerField("Ordem", default=0)

    class Meta:
        ordering = ["ordem", "id"]
        verbose_name = "Integrante da equipe"
        verbose_name_plural = "Integrantes da equipe"

    def clean(self):
        super().clean()

        if self._state.adding and MembroEquipe.objects.count() >= 4:
            raise ValidationError(
                "A equipe pode ter no máximo 4 integrantes."
            )

    @property
    def iniciais(self):
        partes = self.nome.split()
        if len(partes) == 1:
            return partes[0][:2].upper()
        return (partes[0][0] + partes[-1][0]).upper()

    def __str__(self):
        return self.nome

    