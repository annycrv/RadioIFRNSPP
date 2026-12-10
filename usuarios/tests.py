from django.test import TestCase
from django.urls import reverse

from .forms import UsuarioCreationForm, UsuarioInternoCreationForm
from .models import Usuario


class UsuarioInternoFormTests(TestCase):

    def test_formulario_publico_nao_exibe_superusuario(self):
        form = UsuarioCreationForm()

        self.assertNotIn("is_superuser", form.fields)

    def test_formulario_interno_salva_superusuario(self):
        form = UsuarioInternoCreationForm(
            data={
                "username": "novo-admin",
                "first_name": "Novo",
                "email": "novo@example.com",
                "password1": "SenhaForte123!",
                "password2": "SenhaForte123!",
                "is_superuser": True,
            }
        )

        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()

        self.assertTrue(usuario.is_superuser)

    def test_usuario_comum_nao_acessa_cadastro_interno(self):
        usuario = Usuario.objects.create_user(
            username="comum",
            email="comum@example.com",
            password="senha",
        )
        self.client.force_login(usuario)

        resposta = self.client.get(
            reverse("usuarios:usuarios_novo")
        )

        self.assertEqual(resposta.status_code, 403)

# Create your tests here.
