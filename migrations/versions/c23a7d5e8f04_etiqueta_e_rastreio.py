"""etiqueta, rastreio e endereco em campos separados no pedido

[back-23-etiqueta-no-painel] Só ACRESCENTA colunas em "orders", todas podendo ficar vazias.
Nenhum pedido antigo é alterado: eles continuam com o endereço em texto e sem etiqueta.

Revision ID: c23a7d5e8f04
Revises: b17f0e4c92d1
Create Date: 2026-12-23 15:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'c23a7d5e8f04'
down_revision = 'b17f0e4c92d1'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        batch_op.add_column(sa.Column('ship_to', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('shipping_service_id', sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column('shipping_box', sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column('label_id', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('label_status', sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column('tracking_code', sa.String(length=40), nullable=True))
        batch_op.create_index(batch_op.f('ix_orders_label_id'), ['label_id'], unique=True)


def downgrade():
    with op.batch_alter_table('orders', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_orders_label_id'))
        for coluna in ('tracking_code', 'label_status', 'label_id', 'shipping_box', 'shipping_service_id', 'ship_to'):
            batch_op.drop_column(coluna)
