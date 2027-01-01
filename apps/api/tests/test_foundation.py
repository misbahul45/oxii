import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError

from oxii.core.database import Base, import_models

pytestmark = pytest.mark.integration


@pytest.fixture
def migrated_schema() -> Iterator[tuple[sa.Engine, str, UUID, UUID]]:
    url = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert url.host in {"postgres", "localhost", "127.0.0.1"}
    assert url.database == "oxii"
    assert url.username == "oxii"
    engine = sa.create_engine(url.set(drivername="postgresql+psycopg"), pool_size=2)
    schema = f"test_{uuid4().hex}"
    tenant_id = uuid4()
    product_id = uuid4()
    try:
        with engine.begin() as connection:
            connection.execute(sa.schema.CreateSchema(schema))
            connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
            config = Config("alembic.ini")
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            connection.execute(
                Base.metadata.tables["tenants"]
                .insert()
                .values(id=tenant_id, name="Test", slug=str(tenant_id))
            )
            connection.execute(
                Base.metadata.tables["products"]
                .insert()
                .values(id=product_id, tenant_id=tenant_id, sku="LAST", name="Last unit")
            )
            connection.execute(
                Base.metadata.tables["stock_balances"]
                .insert()
                .values(tenant_id=tenant_id, product_id=product_id, quantity=1, reserved=0)
            )
        yield engine, schema, tenant_id, product_id
    finally:
        with engine.begin() as connection:
            connection.execute(sa.text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture
def restricted_role(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> Iterator[tuple[sa.Engine, str, UUID, UUID, str]]:
    engine, schema, tenant_id, product_id = migrated_schema
    role = f"rls_{uuid4().hex[:16]}"
    with engine.begin() as connection:
        connection.execute(sa.text(f'CREATE ROLE "{role}" NOLOGIN NOBYPASSRLS'))
        connection.execute(sa.text(f'GRANT USAGE ON SCHEMA "{schema}" TO "{role}"'))
        connection.execute(
            sa.text(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA "{schema}" '
                f'TO "{role}"'
            )
        )
    try:
        yield engine, schema, tenant_id, product_id, role
    finally:
        with engine.begin() as connection:
            connection.execute(
                sa.text(f'REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA "{schema}" FROM "{role}"')
            )
            connection.execute(sa.text(f'REVOKE USAGE ON SCHEMA "{schema}" FROM "{role}"'))
            connection.execute(sa.text(f'DROP ROLE "{role}"'))


def test_foundation_upgrade_and_integrity() -> None:
    url = sa.engine.make_url(os.environ["DATABASE_DIRECT_URL"])
    assert url.host in {"postgres", "localhost", "127.0.0.1"}
    engine = sa.create_engine(url.set(drivername="postgresql+psycopg"))
    with engine.connect() as connection, connection.begin() as transaction:
        schema = f"test_{uuid4().hex}"
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "8d0821d0ce43")
        tenants = [uuid4(), uuid4()]
        import_models()
        tables = Base.metadata.tables
        for tenant in tenants:
            connection.execute(
                sa.text(
                    "INSERT INTO tenants (id, name, slug, status) "
                    "VALUES (:id, :name, :slug, :status)"
                ),
                {"id": tenant, "name": "A", "slug": str(tenant), "status": "active"},
            )
        command.upgrade(config, "head")
        assert "products" in sa.inspect(connection).get_table_names(schema=schema)
        products = tables["products"]
        balances = tables["stock_balances"]
        first, second = tenants
        product = uuid4()
        connection.execute(
            products.insert().values(id=product, tenant_id=first, sku="A", name="Kopi")
        )
        connection.execute(products.insert().values(tenant_id=second, sku="A", name="Kopi"))
        with pytest.raises(IntegrityError, match="uq_products_sku"), connection.begin_nested():
            connection.execute(products.insert().values(tenant_id=first, sku="A", name="Teh"))
        for tenant, quantity, reserved, constraint in [
            (second, 1, 0, "fk_stock_balances"),
            (first, -1, 0, "ck_stock_balances"),
            (first, 1, 2, "ck_stock_balances"),
        ]:
            with pytest.raises(IntegrityError, match=constraint), connection.begin_nested():
                connection.execute(
                    balances.insert().values(
                        tenant_id=tenant, product_id=product, quantity=quantity, reserved=reserved
                    )
                )
        connection.execute(
            balances.insert().values(
                tenant_id=first, product_id=product, quantity="1.125", reserved="0.125"
            )
        )
        assert str(connection.scalar(sa.select(balances.c.quantity))) == "1.125"
        customer = uuid4()
        connection.execute(
            tables["customers"].insert().values(id=customer, tenant_id=first, code="C", name="A")
        )
        order = uuid4()
        orders = tables["orders"]
        values = {"id": order, "customer_id": customer, "reference": "ORD-1"}
        with pytest.raises(IntegrityError, match="fk_orders"), connection.begin_nested():
            connection.execute(orders.insert().values(**values, tenant_id=second, status="draft"))
        with pytest.raises(IntegrityError, match="ck_orders"), connection.begin_nested():
            connection.execute(orders.insert().values(**values, tenant_id=first, status="unknown"))
        connection.execute(orders.insert().values(**values, tenant_id=first, status="draft"))
        payments = tables["payments"]
        payment = {"tenant_id": first, "order_id": order, "reference": "PAY-1"}
        with pytest.raises(IntegrityError, match="ck_payments"), connection.begin_nested():
            connection.execute(payments.insert().values(**payment, amount=0))
        connection.execute(payments.insert().values(**payment, amount=25000))
        with pytest.raises(IntegrityError, match="uq_payments"), connection.begin_nested():
            connection.execute(payments.insert().values(**payment, amount=25000))
        assert connection.scalar(sa.select(sa.func.sum(payments.c.amount))) == 25000
        command.downgrade(config, "8d0821d0ce43")
        assert not sa.inspect(connection).has_table("products", schema=schema)
        command.upgrade(config, "head")
        assert set(connection.scalars(sa.select(tables["tenants"].c.id))) == set(tenants)
        transaction.rollback()


def test_rls_blocks_cross_tenant_crud_and_missing_context(
    restricted_role: tuple[sa.Engine, str, UUID, UUID, str],
) -> None:
    engine, schema, tenant_id, product_id, role = restricted_role
    other_tenant_id = uuid4()
    with engine.begin() as connection:
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(
            Base.metadata.tables["tenants"]
            .insert()
            .values(id=other_tenant_id, name="Other", slug=str(other_tenant_id))
        )
        other_product_id = uuid4()
        connection.execute(
            Base.metadata.tables["products"]
            .insert()
            .values(
                id=other_product_id,
                tenant_id=other_tenant_id,
                sku="OTHER",
                name="Other tenant product",
            )
        )
        connection.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
        connection.execute(
            sa.text("SELECT set_config('app.tenant_id', :tenant, true)"),
            {"tenant": str(tenant_id)},
        )
        products = Base.metadata.tables["products"]
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 1
        enabled_rls = connection.scalar(
            sa.text(
                "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = :schema AND c.relrowsecurity"
            ),
            {"schema": schema},
        )
        assert enabled_rls == 18
        policies = connection.scalar(
            sa.text("SELECT count(*) FROM pg_policies WHERE schemaname = :schema"),
            {"schema": schema},
        )
        assert policies == 18
        commands = Base.metadata.tables["billing_subscription_commands"]
        command = commands.insert().values(
            actor_account_id=uuid4(),
            action="START_TRIAL",
            key_hash="1" * 64,
            request_hash="2" * 64,
            request_id="isolation-test",
            recorded_at=sa.func.now(),
            response={},
        )
        connection.execute(command.values(business_id=tenant_id))
        with (
            pytest.raises(sa.exc.DBAPIError, match="row-level security"),
            connection.begin_nested(),
        ):
            connection.execute(command.values(business_id=other_tenant_id))
        assert connection.scalar(sa.select(commands.c.business_id)) == tenant_id
        with (
            pytest.raises(sa.exc.DBAPIError, match="row-level security"),
            connection.begin_nested(),
        ):
            connection.execute(
                sa.text(
                    "INSERT INTO workspace_records (tenant_id, kind, id, payload) "
                    "VALUES (:tenant, 'test', :id, '{}')"
                ),
                {"tenant": other_tenant_id, "id": uuid4()},
            )
        with (
            pytest.raises(sa.exc.DBAPIError, match="row-level security"),
            connection.begin_nested(),
        ):
            connection.execute(
                sa.text(
                    "INSERT INTO products (id, tenant_id, sku, name) "
                    "VALUES (:id, :tenant, 'BLOCKED', 'Blocked')"
                ),
                {"id": str(uuid4()), "tenant": str(other_tenant_id)},
            )
        changed = connection.execute(
            sa.text("UPDATE products SET name = 'Changed' WHERE id = :id"),
            {"id": str(product_id)},
        )
        assert changed.rowcount == 1
        with (
            pytest.raises(sa.exc.DBAPIError, match="row-level security"),
            connection.begin_nested(),
        ):
            connection.execute(
                sa.text("UPDATE products SET tenant_id = :other WHERE id = :id"),
                {"other": str(other_tenant_id), "id": str(product_id)},
            )
        allowed_id = uuid4()
        connection.execute(
            sa.text(
                "INSERT INTO products (id, tenant_id, sku, name) "
                "VALUES (:id, :tenant, 'ALLOWED', 'Allowed')"
            ),
            {"id": str(allowed_id), "tenant": str(tenant_id)},
        )
        own_delete = connection.execute(
            sa.text("DELETE FROM products WHERE id = :id"), {"id": str(allowed_id)}
        )
        assert own_delete.rowcount == 1
        hidden = connection.execute(
            sa.text("DELETE FROM products WHERE tenant_id = :tenant"),
            {"tenant": str(other_tenant_id)},
        )
        assert hidden.rowcount == 0
        connection.execute(sa.text("SELECT set_config('app.tenant_id', '', true)"))
        assert connection.scalar(sa.select(sa.func.count()).select_from(commands)) == 0
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 0
        with (
            pytest.raises(sa.exc.DBAPIError, match="row-level security"),
            connection.begin_nested(),
        ):
            connection.execute(
                sa.text(
                    "INSERT INTO products (id, tenant_id, sku, name) "
                    "VALUES (:id, :tenant, 'NO-CONTEXT', 'No context')"
                ),
                {"id": str(uuid4()), "tenant": str(tenant_id)},
            )
        connection.execute(sa.text("RESET ROLE"))
    with engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
        connection.execute(
            sa.text("SELECT set_config('app.tenant_id', :tenant, true)"),
            {"tenant": str(tenant_id)},
        )
        products = Base.metadata.tables["products"]
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 1
        transaction.rollback()
        transaction = connection.begin()
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 0
        transaction.commit()


def test_stock_reservation_conditional_update_serializes_last_unit(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> None:
    engine, schema, tenant_id, product_id = migrated_schema
    barrier = Barrier(2)

    def reserve() -> bool:
        with engine.begin() as connection:
            connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
            barrier.wait(timeout=5)
            result = connection.execute(
                sa.text(
                    "UPDATE stock_balances "
                    "SET reserved = reserved + 1 "
                    "WHERE tenant_id = :tenant AND product_id = :product "
                    "AND quantity - reserved >= 1"
                ),
                {"tenant": str(tenant_id), "product": str(product_id)},
            )
            return result.rowcount == 1

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: reserve(), range(2)))

    assert sorted(results) == [False, True]
    with engine.connect() as connection:
        connection.execute(sa.text(f'SET search_path TO "{schema}"'))
        quantity, reserved = connection.execute(
            sa.text("SELECT quantity, reserved FROM stock_balances WHERE product_id = :product"),
            {"product": str(product_id)},
        ).one()
    assert quantity == 1
    assert reserved == 1


def test_concurrent_product_inserts_enforce_tenant_sku_uniqueness(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> None:
    engine, schema, tenant_id, _ = migrated_schema
    barrier = Barrier(2)

    def insert_product(name: str) -> bool:
        try:
            with engine.begin() as connection:
                connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
                barrier.wait(timeout=5)
                connection.execute(
                    Base.metadata.tables["products"]
                    .insert()
                    .values(id=uuid4(), tenant_id=tenant_id, sku="RACE", name=name)
                )
            return True
        except IntegrityError:
            return False

    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(insert_product, ("First", "Second")))

    assert sorted(results) == [False, True]
    with engine.connect() as connection:
        connection.execute(sa.text(f'SET search_path TO "{schema}"'))
        products = Base.metadata.tables["products"]
        assert (
            connection.scalar(
                sa.select(sa.func.count()).select_from(products).where(products.c.sku == "RACE")
            )
            == 1
        )


def test_required_product_field_and_multitable_rollback_allow_key_reuse(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> None:
    engine, schema, tenant_id, _ = migrated_schema
    products = Base.metadata.tables["products"]
    balances = Base.metadata.tables["stock_balances"]

    with engine.begin() as connection:
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        with pytest.raises(IntegrityError), connection.begin_nested():
            connection.execute(
                products.insert().values(id=uuid4(), tenant_id=tenant_id, sku="MISSING-NAME")
            )

    rolled_back_product_id = uuid4()
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(
            products.insert().values(
                id=rolled_back_product_id,
                tenant_id=tenant_id,
                sku="REUSABLE",
                name="Rolled back",
            )
        )
        connection.execute(
            balances.insert().values(
                tenant_id=tenant_id,
                product_id=rolled_back_product_id,
                quantity=1,
                reserved=2,
            )
        )

    with engine.begin() as connection:
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        assert (
            connection.scalar(
                sa.select(sa.func.count()).select_from(products).where(products.c.sku == "REUSABLE")
            )
            == 0
        )
        connection.execute(
            products.insert().values(
                id=uuid4(), tenant_id=tenant_id, sku="REUSABLE", name="Committed retry"
            )
        )


def test_legacy_job_idempotency_and_dispatch_outbox_constraints(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> None:
    engine, schema, tenant_id, _ = migrated_schema
    second_tenant_id = uuid4()
    second_user_id = uuid4()
    first_user_id = uuid4()
    first_job_id = uuid4()
    second_tenant_job_id = uuid4()
    jobs = Base.metadata.tables["jobs"]
    users = Base.metadata.tables["users"]
    outbox = Base.metadata.tables["dispatch_outbox"]

    with engine.begin() as connection:
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(
            Base.metadata.tables["tenants"]
            .insert()
            .values(id=second_tenant_id, name="Second", slug=str(second_tenant_id))
        )
        connection.execute(
            users.insert(),
            [
                {
                    "id": first_user_id,
                    "tenant_id": tenant_id,
                    "email": f"{first_user_id}@test.invalid",
                    "password_hash": "test",
                },
                {
                    "id": second_user_id,
                    "tenant_id": second_tenant_id,
                    "email": f"{second_user_id}@test.invalid",
                    "password_hash": "test",
                },
            ],
        )
        connection.execute(
            jobs.insert().values(
                id=first_job_id,
                tenant_id=tenant_id,
                user_id=first_user_id,
                task="First request",
                idempotency_key="same-key",
            )
        )
        connection.execute(
            jobs.insert().values(
                id=second_tenant_job_id,
                tenant_id=second_tenant_id,
                user_id=second_user_id,
                task="Other tenant request",
                idempotency_key="same-key",
            )
        )
        with (
            pytest.raises(IntegrityError, match="uq_jobs_tenant_idempotency_key"),
            connection.begin_nested(),
        ):
            connection.execute(
                jobs.insert().values(
                    id=uuid4(),
                    tenant_id=tenant_id,
                    user_id=first_user_id,
                    task="Duplicate request",
                    idempotency_key="same-key",
                )
            )
        with pytest.raises(IntegrityError, match="status_valid"), connection.begin_nested():
            connection.execute(outbox.insert().values(job_id=first_job_id, status="published"))
        with pytest.raises(IntegrityError), connection.begin_nested():
            connection.execute(outbox.insert().values(job_id=uuid4()))
        connection.execute(outbox.insert().values(job_id=first_job_id, status="pending"))
        assert connection.scalar(sa.select(sa.func.count()).select_from(outbox)) == 1


def test_rls_pool_checkout_after_commit_has_no_tenant_context(
    restricted_role: tuple[sa.Engine, str, UUID, UUID, str],
) -> None:
    engine, schema, tenant_id, _, role = restricted_role
    with engine.connect() as connection:
        transaction = connection.begin()
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
        connection.execute(
            sa.text("SELECT set_config('app.tenant_id', :tenant, true)"),
            {"tenant": str(tenant_id)},
        )
        backend_pid = connection.scalar(sa.text("SELECT pg_backend_pid()"))
        products = Base.metadata.tables["products"]
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 1
        transaction.commit()

        transaction = connection.begin()
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}"'))
        connection.execute(sa.text(f'SET LOCAL ROLE "{role}"'))
        assert connection.scalar(sa.text("SELECT pg_backend_pid()")) == backend_pid
        assert connection.scalar(
            sa.text("SELECT NULLIF(current_setting('app.tenant_id', true), '') IS NULL")
        )
        assert connection.scalar(sa.select(sa.func.count()).select_from(products)) == 0
        transaction.commit()


def test_migrated_columns_match_sqlalchemy_metadata(
    migrated_schema: tuple[sa.Engine, str, UUID, UUID],
) -> None:
    engine, schema, _, _ = migrated_schema
    with engine.connect() as connection:
        inspector = sa.inspect(connection)
        database_tables = set(inspector.get_table_names(schema=schema))
        modeled_tables = set(Base.metadata.tables)
        assert modeled_tables <= database_tables
        for table_name in modeled_tables:
            modeled_table = Base.metadata.tables[table_name]
            modeled_columns = modeled_table.columns
            database_columns = {
                column["name"]: column
                for column in inspector.get_columns(table_name, schema=schema)
            }
            assert set(modeled_columns.keys()) == set(database_columns)
            for column_name, modeled_column in modeled_columns.items():
                assert modeled_column.nullable is database_columns[column_name]["nullable"]
            database_primary_key = tuple(
                inspector.get_pk_constraint(table_name, schema=schema)["constrained_columns"]
            )
            assert database_primary_key == tuple(
                column.name for column in modeled_table.primary_key.columns
            )
            database_unique = {
                tuple(constraint["column_names"])
                for constraint in inspector.get_unique_constraints(table_name, schema=schema)
            }
            modeled_unique = {
                tuple(column.name for column in constraint.columns)
                for constraint in modeled_table.constraints
                if isinstance(constraint, sa.UniqueConstraint)
            }
            assert modeled_unique <= database_unique
            database_foreign_keys = {
                (
                    tuple(constraint["constrained_columns"]),
                    constraint["referred_table"],
                    tuple(constraint["referred_columns"]),
                )
                for constraint in inspector.get_foreign_keys(table_name, schema=schema)
            }
            modeled_foreign_keys = {
                (
                    tuple(element.parent.name for element in constraint.elements),
                    constraint.referred_table.name,
                    tuple(element.column.name for element in constraint.elements),
                )
                for constraint in modeled_table.foreign_key_constraints
            }
            assert modeled_foreign_keys <= database_foreign_keys
            database_indexes = {
                index["name"] for index in inspector.get_indexes(table_name, schema=schema)
            }
            modeled_indexes = {index.name for index in modeled_table.indexes}
            assert modeled_indexes <= database_indexes
