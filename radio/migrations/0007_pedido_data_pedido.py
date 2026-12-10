from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):

    dependencies = [
        ('radio', '0006_pedido_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedido',
            name='data_pedido',
            field=models.DateTimeField(
                auto_now_add=True,
                default=timezone.now,
                verbose_name='Data do pedido',
            ),
            preserve_default=False,
        ),
    ]
