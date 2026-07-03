-- ---------------------------------------------------------------------------
-- Banking relational schema (SQLite)
-- Modeled on the bank_lab data dictionary:
--   party, party_name, party_tax_identity,
--   account, account_identifier, account_party_role, account_balance_state,
--   transaction_header, transaction_entry
--
-- Monetary amounts are stored as REAL (Decimal(19,4) in the source model).
-- Timestamps/dates are stored as ISO-8601 TEXT.
-- ---------------------------------------------------------------------------

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS transaction_entry;
DROP TABLE IF EXISTS transaction_header;
DROP TABLE IF EXISTS account_balance_state;
DROP TABLE IF EXISTS account_party_role;
DROP TABLE IF EXISTS account_identifier;
DROP TABLE IF EXISTS account;
DROP TABLE IF EXISTS party_tax_identity;
DROP TABLE IF EXISTS party_name;
DROP TABLE IF EXISTS party;

-- A legal entity: a person or an organization.
CREATE TABLE party (
    party_id    INTEGER PRIMARY KEY,
    type        TEXT NOT NULL CHECK (type IN ('PERSON', 'ORGANIZATION')),
    kyc_status  TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

-- Bitemporal name of a party (valid_from / valid_to).
CREATE TABLE party_name (
    name_id     INTEGER PRIMARY KEY,
    party_id    INTEGER NOT NULL REFERENCES party(party_id),
    full_name   TEXT NOT NULL,
    short_name  TEXT,
    valid_from  TEXT NOT NULL,
    valid_to    TEXT
);

-- Tax identity of a party in a given country.
CREATE TABLE party_tax_identity (
    identity_id  INTEGER PRIMARY KEY,
    party_id     INTEGER NOT NULL REFERENCES party(party_id),
    country_code TEXT NOT NULL,
    tax_number   TEXT NOT NULL,
    is_primary   INTEGER NOT NULL DEFAULT 0
);

-- A financial account.
CREATE TABLE account (
    account_id     INTEGER PRIMARY KEY,
    account_number TEXT NOT NULL UNIQUE,
    currency       TEXT NOT NULL,
    type           TEXT NOT NULL,
    created_at     TEXT NOT NULL
);

-- External identifiers for an account (IBAN, SWIFT/BIC, internal, ...).
CREATE TABLE account_identifier (
    identifier_id INTEGER PRIMARY KEY,
    account_id    INTEGER NOT NULL REFERENCES account(account_id),
    id_type       TEXT NOT NULL,
    id_value      TEXT NOT NULL
);

-- Relationship between an account and a party (OWNER, SIGNATORY, ...).
CREATE TABLE account_party_role (
    role_id     INTEGER PRIMARY KEY,
    account_id  INTEGER NOT NULL REFERENCES account(account_id),
    party_id    INTEGER NOT NULL REFERENCES party(party_id),
    role_type   TEXT NOT NULL,
    valid_from  TEXT NOT NULL,
    valid_to    TEXT
);

-- Current balance snapshot for an account (one row per account).
CREATE TABLE account_balance_state (
    account_id      INTEGER PRIMARY KEY REFERENCES account(account_id),
    posted_balance  REAL NOT NULL,
    pending_balance REAL NOT NULL,
    last_updated_at TEXT NOT NULL,
    version_id      INTEGER NOT NULL
);

-- The header of a (double-entry) transaction.
CREATE TABLE transaction_header (
    transaction_id INTEGER PRIMARY KEY,
    reference_code TEXT NOT NULL UNIQUE,
    event_time     TEXT NOT NULL,
    booking_date   TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('PENDING', 'POSTED', 'REVERSED')),
    description    TEXT,
    metadata       TEXT
);

-- A single leg of a transaction (a DEBIT or CREDIT against one account).
CREATE TABLE transaction_entry (
    entry_id          INTEGER PRIMARY KEY,
    transaction_id    INTEGER NOT NULL REFERENCES transaction_header(transaction_id),
    account_id        INTEGER NOT NULL REFERENCES account(account_id),
    direction         TEXT NOT NULL CHECK (direction IN ('DEBIT', 'CREDIT')),
    amount            REAL NOT NULL,
    currency          TEXT NOT NULL,
    layer             TEXT NOT NULL,
    previous_entry_id INTEGER REFERENCES transaction_entry(entry_id)
);

CREATE INDEX idx_party_name_party        ON party_name(party_id);
CREATE INDEX idx_tax_identity_party      ON party_tax_identity(party_id);
CREATE INDEX idx_acct_identifier_account ON account_identifier(account_id);
CREATE INDEX idx_role_account            ON account_party_role(account_id);
CREATE INDEX idx_role_party              ON account_party_role(party_id);
CREATE INDEX idx_entry_transaction       ON transaction_entry(transaction_id);
CREATE INDEX idx_entry_account           ON transaction_entry(account_id);
