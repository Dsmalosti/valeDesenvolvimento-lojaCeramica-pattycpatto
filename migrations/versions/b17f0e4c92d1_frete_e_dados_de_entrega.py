"""frete e dados de entrega no pedido

[back-17-frete-e-dados-de-entrega] Só ACRESCENTA colunas em "orders". Nenhum pedido antigo é alterado:
eles ficam com frete 0 e sem CPF e telefone.

Revision ID: b17f0e4c92d1
Revises: 8c2d51f0a7b3
Create Date: 2026-12-19 18:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b17f0e4c92d1'
down_revision = '8c2d51f0a7b3'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        batch_op.add_column(sa.Column('customer_cpf', sa.String(length=11), nullable=True))
        batch_op.add_column(sa.Column('customer_phone', sa.String(length=11), nullable=True))
        batch_op.add_column(sa.Column('shipping_service', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('shipping_days', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('shipping_cents', sa.Integer(), server_default='0', nullable=False))


def downgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        for coluna in ('shipping_cents', 'shipping_days', 'shipping_service', 'customer_phone', 'customer_cpf'):
            batch_op.drop_column(coluna)
