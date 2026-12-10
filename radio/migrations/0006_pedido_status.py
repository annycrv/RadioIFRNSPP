from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('radio', '0005_delete_comentario'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedido',
            name='status',
            field=models.CharField(
                choices=[
                    ('pendente', 'Pendente'),
                    ('aprovado', 'Aprovado'),
                    ('recusado', 'Recusado'),
                    ('executado', 'Executado'),
                ],
                default='pendente',
                max_length=10,
                verbose_name='Situação',
            ),
        ),
    ]
