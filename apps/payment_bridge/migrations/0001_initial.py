import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='BridgeNonce',
            fields=[
                ('digest', models.CharField(max_length=64, primary_key=True, serialize=False)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
        ),
        migrations.CreateModel(
            name='BridgePayment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('order_id', models.UUIDField(unique=True)),
                ('amount_rial', models.PositiveBigIntegerField()),
                ('state', models.CharField(choices=[('new', 'آمادهٔ پرداخت'), ('creating', 'در حال ایجاد درگاه'), ('pending', 'در انتظار پرداخت'), ('unknown', 'نیازمند بررسی'), ('paid', 'تأییدشده'), ('failed', 'ناموفق'), ('expired', 'مهلت شروع تمام شده')], default='new', max_length=16)),
                ('track_id', models.CharField(blank=True, max_length=40, null=True, unique=True)),
                ('ref_id', models.CharField(blank=True, max_length=80)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField()),
                ('checked_at', models.DateTimeField(blank=True, null=True)),
                ('verified_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={
                'ordering': ['-created_at'],
                'constraints': [models.CheckConstraint(condition=models.Q(('amount_rial__gte', 10000)), name='bridge_min_amount')],
            },
        ),
    ]
