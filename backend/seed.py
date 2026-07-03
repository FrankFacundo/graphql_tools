"""Reproducible synthetic banking data generator.

Deterministic: a fixed-seed PRNG means running this always produces the same
database, so demo queries and screenshots stay stable.

Run with:  python -m backend.seed   (from the repo root)
       or:  python seed.py           (from the backend/ dir)
"""
from __future__ import annotations

import json
import os
import random
from datetime import datetime, timedelta, timezone

try:  # allow running both as a module and as a script
    from . import db as db_mod
except ImportError:  # pragma: no cover
    import db as db_mod  # type: ignore

SEED = int(os.environ.get("SEED", "42"))
N_PARTIES = int(os.environ.get("N_PARTIES", "40"))
N_TRANSACTIONS = int(os.environ.get("N_TRANSACTIONS", "300"))

rng = random.Random(SEED)

FIRST = ["Marie", "Jean", "Sophie", "Luc", "Emma", "Hugo", "Chloe", "Louis",
         "Lea", "Nathan", "Alice", "Paul"]
LAST = ["Martin", "Bernard", "Dubois", "Thomas", "Robert", "Petit", "Durand",
        "Leroy", "Moreau", "Simon"]
ORGS = ["Atlas SARL", "Boreal SA", "Cygnus Group", "Delta Logistics",
        "Everest Holdings", "Fjord Capital", "Helios Energy"]
CURRENCIES = ["EUR", "USD", "GBP"]
ACCOUNT_TYPES = ["CHECKING", "SAVINGS", "BUSINESS"]
KYC = ["VERIFIED", "PENDING", "REVIEW"]
TX_STATUS = ["POSTED", "POSTED", "POSTED", "PENDING", "REVERSED"]
TX_DESCRIPTIONS = ["Card payment", "Incoming transfer", "Outgoing transfer",
                   "Direct debit", "Salary", "Refund", "Fee",
                   "ATM withdrawal", "Standing order"]

EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)


def iso(days_ago: int) -> str:
    return (EPOCH - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")


def money(lo: float, hi: float) -> float:
    return round(rng.uniform(lo, hi), 2)


def main() -> None:
    db_mod.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = db_mod.connect(db_mod.DB_PATH)

    print(f"Applying schema from {db_mod.SCHEMA_PATH} ...")
    conn.executescript(db_mod.SCHEMA_PATH.read_text())

    name_id = tax_id = account_id = identifier_id = role_id = entry_id = 1
    account_balances: dict[int, float] = {}
    account_currency: dict[int, str] = {}

    with conn:  # single transaction
        # --- Parties, names, tax identities, accounts, roles, balances ---
        for party_id in range(1, N_PARTIES + 1):
            is_org = rng.random() < 0.3
            ptype = "ORGANIZATION" if is_org else "PERSON"
            created = iso(rng.randint(400, 1200))
            conn.execute(
                "INSERT INTO party (party_id, type, kyc_status, created_at) VALUES (?, ?, ?, ?)",
                (party_id, ptype, rng.choice(KYC), created),
            )

            full_name = rng.choice(ORGS) if is_org else f"{rng.choice(FIRST)} {rng.choice(LAST)}"
            short_name = full_name.split(" ")[0]
            conn.execute(
                "INSERT INTO party_name (name_id, party_id, full_name, short_name, valid_from, valid_to)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (name_id, party_id, full_name, short_name, created, None),
            )
            name_id += 1

            country = rng.choice(["FR", "FR", "DE", "ES", "GB"])
            conn.execute(
                "INSERT INTO party_tax_identity (identity_id, party_id, country_code, tax_number, is_primary)"
                " VALUES (?, ?, ?, ?, ?)",
                (tax_id, party_id, country, f"{country}{rng.randint(100000000, 999999999)}", 1),
            )
            tax_id += 1

            for _ in range(rng.randint(1, 2)):
                currency = rng.choice(CURRENCIES)
                acc_number = f"AC{account_id:08d}"
                conn.execute(
                    "INSERT INTO account (account_id, account_number, currency, type, created_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (account_id, acc_number, currency, rng.choice(ACCOUNT_TYPES), created),
                )
                account_currency[account_id] = currency

                iban = f"FR76{rng.randint(1000, 9999)}{rng.randint(100000, 999999)}{account_id:04d}"
                conn.execute(
                    "INSERT INTO account_identifier (identifier_id, account_id, id_type, id_value)"
                    " VALUES (?, ?, ?, ?)",
                    (identifier_id, account_id, "IBAN", iban),
                )
                identifier_id += 1
                conn.execute(
                    "INSERT INTO account_identifier (identifier_id, account_id, id_type, id_value)"
                    " VALUES (?, ?, ?, ?)",
                    (identifier_id, account_id, "BIC", f"BANKFR{rng.randint(10, 99)}"),
                )
                identifier_id += 1

                conn.execute(
                    "INSERT INTO account_party_role (role_id, account_id, party_id, role_type, valid_from, valid_to)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (role_id, account_id, party_id, "OWNER", created, None),
                )
                role_id += 1

                posted = money(100, 50000)
                account_balances[account_id] = posted
                conn.execute(
                    "INSERT INTO account_balance_state (account_id, posted_balance, pending_balance, last_updated_at, version_id)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (account_id, posted, money(0, 500), created, 1),
                )
                account_id += 1

        max_account = account_id - 1

        # --- Transactions: double-entry legs between two distinct accounts ---
        for tx_id in range(1, N_TRANSACTIONS + 1):
            frm = rng.randint(1, max_account)
            to = rng.randint(1, max_account)
            while to == frm:
                to = rng.randint(1, max_account)

            currency = account_currency.get(frm, "EUR")
            amount = money(5, 4000)
            event_time = iso(rng.randint(0, 365))
            status = rng.choice(TX_STATUS)
            metadata = json.dumps(
                {"channel": rng.choice(["WEB", "MOBILE", "BRANCH", "API"]),
                 "risk": rng.randint(0, 100)}
            )

            conn.execute(
                "INSERT INTO transaction_header (transaction_id, reference_code, event_time, booking_date, status, description, metadata)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (tx_id, f"TX-{tx_id:06d}", event_time, event_time[:10], status,
                 rng.choice(TX_DESCRIPTIONS), metadata),
            )

            debit_id = entry_id
            conn.execute(
                "INSERT INTO transaction_entry (entry_id, transaction_id, account_id, direction, amount, currency, layer, previous_entry_id)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (debit_id, tx_id, frm, "DEBIT", amount, currency, "CLEARING", None),
            )
            entry_id += 1
            conn.execute(
                "INSERT INTO transaction_entry (entry_id, transaction_id, account_id, direction, amount, currency, layer, previous_entry_id)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (entry_id, tx_id, to, "CREDIT", amount, currency, "CLEARING", debit_id),
            )
            entry_id += 1

            if status == "POSTED":
                account_balances[frm] = account_balances.get(frm, 0) - amount
                account_balances[to] = account_balances.get(to, 0) + amount

        # Reflect posted transactions into the balance snapshots.
        for acc, bal in account_balances.items():
            conn.execute(
                "UPDATE account_balance_state SET posted_balance = ?, version_id = version_id + 1, last_updated_at = ? WHERE account_id = ?",
                (round(bal, 2), iso(0), acc),
            )

    tables = ["party", "party_name", "party_tax_identity", "account",
              "account_identifier", "account_party_role", "account_balance_state",
              "transaction_header", "transaction_entry"]
    print("Seed complete:")
    for t in tables:
        n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:<22} {n}")
    print(f"\nDatabase written to {db_mod.DB_PATH}")
    conn.close()


if __name__ == "__main__":
    main()
