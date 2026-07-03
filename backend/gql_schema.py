"""Strawberry GraphQL schema over the banking SQLite tables.

Python field names are snake_case; Strawberry exposes them as camelCase in the
GraphQL API (e.g. ``kyc_status`` -> ``kycStatus``), which is what the web app
expects.
"""
from __future__ import annotations

import enum
import sqlite3
from typing import Optional

import strawberry

try:
    from . import db
except ImportError:  # pragma: no cover - running as a plain script
    import db  # type: ignore


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #
@strawberry.enum
class PartyType(enum.Enum):
    PERSON = "PERSON"
    ORGANIZATION = "ORGANIZATION"


@strawberry.enum
class TxStatus(enum.Enum):
    PENDING = "PENDING"
    POSTED = "POSTED"
    REVERSED = "REVERSED"


@strawberry.enum
class EntryDirection(enum.Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


# --------------------------------------------------------------------------- #
# Object types
#   Scalar columns are dataclass fields; foreign keys we only need internally
#   are strawberry.Private; relationships are @strawberry.field resolvers.
# --------------------------------------------------------------------------- #
@strawberry.type(description="A legal entity that owns accounts: a person or an organization.")
class Party:
    party_id: strawberry.ID
    type: PartyType
    kyc_status: str
    created_at: str

    @strawberry.field(description="Current and historical names of this party.")
    def names(self) -> list["PartyName"]:
        return [PartyName.from_row(r) for r in db.query(
            "SELECT * FROM party_name WHERE party_id = ? ORDER BY name_id", (self.party_id,))]

    @strawberry.field(description="Tax identities held by this party across countries.")
    def tax_identities(self) -> list["PartyTaxIdentity"]:
        return [PartyTaxIdentity.from_row(r) for r in db.query(
            "SELECT * FROM party_tax_identity WHERE party_id = ? ORDER BY identity_id", (self.party_id,))]

    @strawberry.field(description="Account relationships held by this party.")
    def account_roles(self) -> list["AccountPartyRole"]:
        return [AccountPartyRole.from_row(r) for r in db.query(
            "SELECT * FROM account_party_role WHERE party_id = ? ORDER BY role_id", (self.party_id,))]

    @strawberry.field(description="The primary currently-valid display name, if any.")
    def display_name(self) -> Optional[str]:
        row = db.query_one(
            "SELECT full_name FROM party_name WHERE party_id = ? AND valid_to IS NULL ORDER BY name_id LIMIT 1",
            (self.party_id,))
        return row["full_name"] if row else None

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "Party":
        return cls(party_id=strawberry.ID(str(r["party_id"])), type=PartyType(r["type"]),
                   kyc_status=r["kyc_status"], created_at=r["created_at"])


@strawberry.type(description="A bitemporal name record for a party.")
class PartyName:
    name_id: strawberry.ID
    full_name: str
    short_name: Optional[str]
    valid_from: str
    valid_to: Optional[str]
    _party_id: strawberry.Private[int]

    @strawberry.field
    def party(self) -> Party:
        return _party_by_id(self._party_id)

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "PartyName":
        return cls(name_id=strawberry.ID(str(r["name_id"])), full_name=r["full_name"],
                   short_name=r["short_name"], valid_from=r["valid_from"],
                   valid_to=r["valid_to"], _party_id=r["party_id"])


@strawberry.type(description="A tax identity of a party in a given country.")
class PartyTaxIdentity:
    identity_id: strawberry.ID
    country_code: str
    tax_number: str
    is_primary: bool
    _party_id: strawberry.Private[int]

    @strawberry.field
    def party(self) -> Party:
        return _party_by_id(self._party_id)

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "PartyTaxIdentity":
        return cls(identity_id=strawberry.ID(str(r["identity_id"])), country_code=r["country_code"],
                   tax_number=r["tax_number"], is_primary=bool(r["is_primary"]), _party_id=r["party_id"])


@strawberry.type(description="A financial account.")
class Account:
    account_id: strawberry.ID
    account_number: str
    currency: str
    type: str
    created_at: str

    @strawberry.field
    def identifiers(self) -> list["AccountIdentifier"]:
        return [AccountIdentifier.from_row(r) for r in db.query(
            "SELECT * FROM account_identifier WHERE account_id = ? ORDER BY identifier_id", (self.account_id,))]

    @strawberry.field
    def party_roles(self) -> list["AccountPartyRole"]:
        return [AccountPartyRole.from_row(r) for r in db.query(
            "SELECT * FROM account_party_role WHERE account_id = ? ORDER BY role_id", (self.account_id,))]

    @strawberry.field
    def balance(self) -> Optional["AccountBalanceState"]:
        row = db.query_one("SELECT * FROM account_balance_state WHERE account_id = ?", (self.account_id,))
        return AccountBalanceState.from_row(row) if row else None

    @strawberry.field(description="Transaction legs booked against this account (newest first).")
    def entries(self, limit: int = 25) -> list["TransactionEntry"]:
        return [TransactionEntry.from_row(r) for r in db.query(
            "SELECT * FROM transaction_entry WHERE account_id = ? ORDER BY entry_id DESC LIMIT ?",
            (self.account_id, limit))]

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "Account":
        return cls(account_id=strawberry.ID(str(r["account_id"])), account_number=r["account_number"],
                   currency=r["currency"], type=r["type"], created_at=r["created_at"])


@strawberry.type(description="An external identifier for an account (IBAN, BIC, ...).")
class AccountIdentifier:
    identifier_id: strawberry.ID
    id_type: str
    id_value: str
    _account_id: strawberry.Private[int]

    @strawberry.field
    def account(self) -> Account:
        return _account_by_id(self._account_id)

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "AccountIdentifier":
        return cls(identifier_id=strawberry.ID(str(r["identifier_id"])), id_type=r["id_type"],
                   id_value=r["id_value"], _account_id=r["account_id"])


@strawberry.type(description="Links an account to a party with a role (OWNER, SIGNATORY, ...).")
class AccountPartyRole:
    role_id: strawberry.ID
    role_type: str
    valid_from: str
    valid_to: Optional[str]
    _account_id: strawberry.Private[int]
    _party_id: strawberry.Private[int]

    @strawberry.field
    def account(self) -> Account:
        return _account_by_id(self._account_id)

    @strawberry.field
    def party(self) -> Party:
        return _party_by_id(self._party_id)

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "AccountPartyRole":
        return cls(role_id=strawberry.ID(str(r["role_id"])), role_type=r["role_type"],
                   valid_from=r["valid_from"], valid_to=r["valid_to"],
                   _account_id=r["account_id"], _party_id=r["party_id"])


@strawberry.type(description="Current balance snapshot for an account.")
class AccountBalanceState:
    posted_balance: float
    pending_balance: float
    last_updated_at: str
    version_id: int
    _account_id: strawberry.Private[int]

    @strawberry.field
    def account(self) -> Account:
        return _account_by_id(self._account_id)

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "AccountBalanceState":
        return cls(posted_balance=r["posted_balance"], pending_balance=r["pending_balance"],
                   last_updated_at=r["last_updated_at"], version_id=r["version_id"],
                   _account_id=r["account_id"])


@strawberry.type(description="The header of a double-entry transaction.")
class TransactionHeader:
    transaction_id: strawberry.ID
    reference_code: str
    event_time: str
    booking_date: str
    status: TxStatus
    description: Optional[str]
    metadata: Optional[str]

    @strawberry.field(description="All legs (entries) of this transaction.")
    def entries(self) -> list["TransactionEntry"]:
        return [TransactionEntry.from_row(r) for r in db.query(
            "SELECT * FROM transaction_entry WHERE transaction_id = ? ORDER BY entry_id", (self.transaction_id,))]

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "TransactionHeader":
        return cls(transaction_id=strawberry.ID(str(r["transaction_id"])), reference_code=r["reference_code"],
                   event_time=r["event_time"], booking_date=r["booking_date"], status=TxStatus(r["status"]),
                   description=r["description"], metadata=r["metadata"])


@strawberry.type(description="A single leg of a transaction: a DEBIT or CREDIT against one account.")
class TransactionEntry:
    entry_id: strawberry.ID
    direction: EntryDirection
    amount: float
    currency: str
    layer: str
    _transaction_id: strawberry.Private[int]
    _account_id: strawberry.Private[int]
    _previous_entry_id: strawberry.Private[Optional[int]]

    @strawberry.field
    def transaction(self) -> TransactionHeader:
        row = db.query_one("SELECT * FROM transaction_header WHERE transaction_id = ?", (self._transaction_id,))
        return TransactionHeader.from_row(row)  # type: ignore[arg-type]

    @strawberry.field
    def account(self) -> Account:
        return _account_by_id(self._account_id)

    @strawberry.field(description="The paired/previous entry within the same transaction, if any.")
    def previous_entry(self) -> Optional["TransactionEntry"]:
        if not self._previous_entry_id:
            return None
        row = db.query_one("SELECT * FROM transaction_entry WHERE entry_id = ?", (self._previous_entry_id,))
        return TransactionEntry.from_row(row) if row else None

    @classmethod
    def from_row(cls, r: sqlite3.Row) -> "TransactionEntry":
        return cls(entry_id=strawberry.ID(str(r["entry_id"])), direction=EntryDirection(r["direction"]),
                   amount=r["amount"], currency=r["currency"], layer=r["layer"],
                   _transaction_id=r["transaction_id"], _account_id=r["account_id"],
                   _previous_entry_id=r["previous_entry_id"])


# --------------------------------------------------------------------------- #
# Internal lookups
# --------------------------------------------------------------------------- #
def _party_by_id(party_id: int) -> Party:
    row = db.query_one("SELECT * FROM party WHERE party_id = ?", (party_id,))
    return Party.from_row(row)  # type: ignore[arg-type]


def _account_by_id(account_id: int) -> Account:
    row = db.query_one("SELECT * FROM account WHERE account_id = ?", (account_id,))
    return Account.from_row(row)  # type: ignore[arg-type]


# --------------------------------------------------------------------------- #
# Root query
# --------------------------------------------------------------------------- #
@strawberry.type
class Query:
    @strawberry.field(description="List parties with pagination.")
    def parties(self, limit: int = 25, offset: int = 0) -> list[Party]:
        return [Party.from_row(r) for r in db.query(
            "SELECT * FROM party ORDER BY party_id LIMIT ? OFFSET ?", (limit, offset))]

    @strawberry.field(description="Fetch a single party by id.")
    def party(self, party_id: strawberry.ID) -> Optional[Party]:
        row = db.query_one("SELECT * FROM party WHERE party_id = ?", (int(party_id),))
        return Party.from_row(row) if row else None

    @strawberry.field(description="List accounts with pagination.")
    def accounts(self, limit: int = 25, offset: int = 0) -> list[Account]:
        return [Account.from_row(r) for r in db.query(
            "SELECT * FROM account ORDER BY account_id LIMIT ? OFFSET ?", (limit, offset))]

    @strawberry.field
    def account(self, account_id: strawberry.ID) -> Optional[Account]:
        row = db.query_one("SELECT * FROM account WHERE account_id = ?", (int(account_id),))
        return Account.from_row(row) if row else None

    @strawberry.field(description="List transactions, newest first, optionally filtered by status.")
    def transactions(self, limit: int = 25, offset: int = 0,
                     status: Optional[TxStatus] = None) -> list[TransactionHeader]:
        if status is not None:
            rows = db.query(
                "SELECT * FROM transaction_header WHERE status = ? ORDER BY event_time DESC LIMIT ? OFFSET ?",
                (status.value, limit, offset))
        else:
            rows = db.query(
                "SELECT * FROM transaction_header ORDER BY event_time DESC LIMIT ? OFFSET ?", (limit, offset))
        return [TransactionHeader.from_row(r) for r in rows]

    @strawberry.field
    def transaction(self, transaction_id: strawberry.ID) -> Optional[TransactionHeader]:
        row = db.query_one("SELECT * FROM transaction_header WHERE transaction_id = ?", (int(transaction_id),))
        return TransactionHeader.from_row(row) if row else None

    @strawberry.field(description="Free-text search over party names.")
    def search_parties(self, query: str, limit: int = 10) -> list[Party]:
        rows = db.query(
            "SELECT DISTINCT p.* FROM party p JOIN party_name n ON n.party_id = p.party_id "
            "WHERE n.full_name LIKE ? COLLATE NOCASE ORDER BY p.party_id LIMIT ?",
            (f"%{query}%", limit))
        return [Party.from_row(r) for r in rows]


schema = strawberry.Schema(query=Query)
