"""Idempotent development seed data for TrackFlow inventory."""

from sqlmodel import Session, select

from .auth_database import users_table
from .inventory_models import SKU, StockEntry, StockExit

SEED_USER_EMAIL = "inventory-seed@trackflow.local"
SEED_USER_NAME = "TrackFlow Inventory Seed Operator"

SEED_SKUS = (
    {
        "name": "Zapatilla blanca clásica - Talla 42",
        "sku": "CLT-SNK-W-42",
        "client_name": "PureStep Footwear",
        "client_id": "123e4567-e89b-42d3-a456-426614174001",
        "category": "fashion",
        "warehouse": "LA",
    },
    {
        "name": "Zapatilla blanca clásica - Talla 42",
        "sku": "CLT-SNK-W-42-Z",
        "client_name": "PureStep Footwear",
        "client_id": "123e4567-e89b-42d3-a456-426614174001",
        "category": "fashion",
        "warehouse": "ZGZ",
    },
    {
        "name": "Auriculares inalámbricos Pro",
        "sku": "TEC-EAR-001",
        "client_name": "SoundWave Electronics",
        "client_id": "123e4567-e89b-42d3-a456-426614174002",
        "category": "electronics",
        "warehouse": "LA",
    },
    {
        "name": "Sérum facial hidratante 30ml",
        "sku": "CSM-SRM-030",
        "client_name": "GlowLab Cosmetics",
        "client_id": "123e4567-e89b-42d3-a456-426614174003",
        "category": "cosmetics",
        "warehouse": "ZGZ",
    },
    {
        "name": "Chino slim fit - marino 32/32",
        "sku": "CLT-CHN-N-32",
        "client_name": "UrbanThread",
        "client_id": "123e4567-e89b-42d3-a456-426614174004",
        "category": "fashion",
        "warehouse": "LA",
    },
    {
        "name": "Cargador rápido USB-C 65W",
        "sku": "TEC-CHG-065",
        "client_name": "SoundWave Electronics",
        "client_id": "123e4567-e89b-42d3-a456-426614174002",
        "category": "electronics",
        "warehouse": "ZGZ",
    },
)

# Entries/exits refer to SKU codes, so IDs are resolved from the current database.
SEED_ENTRIES = (
    {"sku": "CLT-SNK-W-42", "quantity": 24, "reference": "PO-2024-0098"},
    {"sku": "CLT-SNK-W-42", "quantity": 16, "reference": "GR-LA-0234"},
    {"sku": "CLT-SNK-W-42-Z", "quantity": 18, "reference": "PO-2024-0102"},
    {"sku": "TEC-EAR-001", "quantity": 10, "reference": "GR-LA-0241"},
    {"sku": "CSM-SRM-030", "quantity": 12, "reference": "PO-2024-0108"},
)

SEED_EXITS = (
    {
        "sku": "CLT-SNK-W-42",
        "quantity": 8,
        "exit_type": "dispatch",
        "tracking_number": "1Z999AA10123456784",
    },
    {
        "sku": "CLT-SNK-W-42",
        "quantity": 2,
        "exit_type": "loss",
        "tracking_number": None,
    },
    {
        "sku": "CLT-SNK-W-42-Z",
        "quantity": 5,
        "exit_type": "dispatch",
        "tracking_number": "1Z999AA10123456785",
    },
    {
        "sku": "TEC-EAR-001",
        "quantity": 1,
        "exit_type": "loss",
        "tracking_number": None,
    },
)


def _seed_user_uuid() -> str:
    """Return a stable TinyDB user ID, creating only an auth user if absent."""
    from .auth_models import UserRole
    from .auth_service import create_user, get_user_by_email

    existing = get_user_by_email(SEED_USER_EMAIL)
    if existing is None:
        existing = create_user(
            SEED_USER_EMAIL,
            "trackflow-local-seed-password",
            UserRole.USER,
            name=SEED_USER_NAME,
        )
    return str(existing["id"])


def seed_inventory(session: Session, user_uuid: str | None = None) -> dict[str, int]:
    """Insert missing briefing records only; return SKU-code to current stock.

    A TinyDB user UUID is reused for seeded movements. Pass ``user_uuid`` to
    use an existing operator; otherwise a clearly named local seed user is
    created/reused in TinyDB. No SQLModel user table is introduced.
    """
    user_uuid = str(user_uuid) if user_uuid is not None else _seed_user_uuid()
    skus: dict[str, SKU] = {}
    for values in SEED_SKUS:
        sku = session.exec(select(SKU).where(SKU.sku == values["sku"])).first()
        if sku is None:
            sku = SKU(**values)
            session.add(sku)
            session.flush()
        skus[values["sku"]] = sku

    for values in SEED_ENTRIES:
        sku = skus[values["sku"]]
        exists = session.exec(select(StockEntry).where(
            StockEntry.sku_id == sku.id,
            StockEntry.reference == values["reference"],
        )).first()
        if exists is None:
            session.add(StockEntry(
                sku_id=sku.id,
                quantity=values["quantity"],
                reference=values["reference"],
                warehouse=sku.warehouse,
                user_uuid=user_uuid,
            ))

    for values in SEED_EXITS:
        sku = skus[values["sku"]]
        exists = session.exec(select(StockExit).where(
            StockExit.sku_id == sku.id,
            StockExit.exit_type == values["exit_type"],
            StockExit.tracking_number == values["tracking_number"],
        )).first()
        if exists is None:
            session.add(StockExit(
                sku_id=sku.id,
                quantity=values["quantity"],
                exit_type=values["exit_type"],
                tracking_number=values["tracking_number"],
                warehouse=sku.warehouse,
                user_uuid=user_uuid,
            ))

    session.commit()
    return _current_seed_stocks(session)


def _current_seed_stocks(session: Session) -> dict[str, int]:
    from .inventory_service import get_sku_stock

    return {
        code: get_sku_stock(session, session.exec(
            select(SKU).where(SKU.sku == code)
        ).one())
        for code in (item["sku"] for item in SEED_SKUS)
    }
