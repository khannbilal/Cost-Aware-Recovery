"""Option B.2 — Out-of-template paraphrased & noisy error-signature parser stress test.

Strictly READ-ONLY against 04_code/src/governor/primal_dual.py (does NOT edit or tune parser).
Builds & saves a 240-case pre-labeled JSONL corpus disjoint from chaos_schedules.yaml BEFORE
invoking extract_error_signature.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

REPO = Path(
    r"C:\Users\Admin\.gemini\antigravity\brain\86ecde77-78b6-4545-93b3-26020f51ccfd\scratch\repo_mirror\SYSTEM_1__RESEARCH"
)
OUT_DIR = REPO / "05_experiments_and_data" / "supplementary_option_b"
OUT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(REPO / "04_code"))

GATE_SET = {"authorization_mismatch", "missing_entity_fk"}


def build_corpus() -> list[dict]:
    cases: list[dict] = []
    idx = 0

    def add(group: str, expected_sig: str, tax: str | None, msg: str, payload, note: str, is_unseen_paraphrase: bool = False) -> None:
        nonlocal idx
        idx += 1
        cases.append({
            "case_id": f"STRESS-{idx:03d}",
            "group": group,
            "expected_signature": expected_sig,
            "expected_direct_gate_eligible": expected_sig in GATE_SET,
            "error_taxonomy": tax,
            "error_message": msg,
            "raw_payload": payload,
            "is_unseen_paraphrase": is_unseen_paraphrase,
            "provenance_note": note,
        })

    # 1. authorization_mismatch (30 cases: 12 lexical-overlap paraphrases, 18 unseen non-keyword paraphrases)
    auth_lex = [
        ("HTTP 403 Forbidden: session token lacks access to account row", {"account_id": "a-10"}),
        ("PostgreSQL RLS: permission denied for table shipments", {"shipment_id": "s-4"}),
        ("REST gateway: principal is not authorized to modify booking", {"booking_id": "b-9"}),
        ("API error: unauthorized attempt to cancel invoice", {"invoice_id": "i-2"}),
        ("Auth middleware rejected caller_id mismatch on refund", {"order_id": "o-5"}),
        ("Ownership check failed: tenant mismatch on resource", {"record_id": "r-8"}),
        ("SQLite trigger aborted: caller does not own target reservation", {"reservation_id": "res-3"}),
        ("IAM guard: permission denied while invoking transfer endpoint", {"account_id": "a-3"}),
        ("Policy engine: forbidden mutation on protected ledger entry", {"entry_id": "e-1"}),
        ("RPC 7: unauthorized caller tried to update shipping destination", {"order_id": "o-77"}),
        ("GraphQL error: user is not authorized for field editPlan", {"plan_id": "p-2"}),
        ("Tenant ACL: resource ownership violation detected in pre-hook", {"doc_id": "d-11"}),
    ]
    for m, p in auth_lex:
        add("auth_lexical_paraphrase", "authorization_mismatch", "SemanticConstraint", m, p, "Out-of-template lexical paraphrase of auth/ownership failure", False)

    auth_unseen = [
        ("HTTP 403: caller lacks privilege to mutate resource", {"id": "x1"}),
        ("RLS policy blocked row update for current tenant role", {"row_id": "r1"}),
        ("Insufficient OAuth scope 'billing:write' for endpoint /charges", {"charge_id": "c9"}),
        ("Actor identity differs from registered account holder", {"account_id": "a8"}),
        ("Access control list denied write operation on bucket object", {"key": "k2"}),
        ("JWT subject claim has no write grant for workspace 19", {"ws": 19}),
        ("RBAC gate refused mutation: viewer role cannot issue refunds", {"order_id": "o12"}),
        ("Cross-tenant access rejected by row security predicate", {"tenant": "t2"}),
        ("Signed principal cannot act on behalf of another subscriber", {"sub_id": "s7"}),
        ("401 Invalid session scope for privileged customer operation", {"cust_id": "u3"}),
        ("Security barrier: requesting profile cannot edit peer itinerary", {"pnr": "AB12"}),
        ("Delegation token expired or lacks required admin entitlement", {"task": "t1"}),
        ("Entitled user check returned false during pre-commit guard", {"item": "i4"}),
        ("Caller identity not listed among collaborators for file patch", {"path": "/doc.md"}),
        ("Gateway rejected request: mismatched bearer identity vs subject", {"id": "m5"}),
        ("Mutating call blocked: insufficient privileges on target ledger", {"ledger": "L1"}),
        ("Enterprise SSO policy disallows cross-department ticket edits", {"ticket": "TK9"}),
        ("Scope validation failed: read-only API key cannot delete record", {"rec": "R22"}),
    ]
    for m, p in auth_unseen:
        add("auth_unseen_paraphrase", "authorization_mismatch", "SemanticConstraint", m, p, "Out-of-template non-keyword paraphrase of auth/ownership failure", True)

    # 2. missing_entity_fk (30 cases: 12 lexical-overlap paraphrases, 18 unseen non-keyword paraphrases)
    fk_lex = [
        ("PostgreSQL IntegrityError: foreign key constraint violated on customer_id", {"customer_id": "c-9"}),
        ("SQLite: FOREIGN KEY constraint failed during insert", {"order_id": "o-9"}),
        ("HTTP 404: requested booking record not found in primary store", {"booking_id": "b-1"}),
        ("ORM lookup error: target order does not exist", {"order_id": "o-2"}),
        ("REST API: missing entity reference in shipping update payload", {"address_id": "ad-3"}),
        ("Query returned error: no such record in table plans", {"plan_id": "pl-4"}),
        ("GraphQL resolver: unknown entity id supplied for refund", {"refund_id": "rf-5"}),
        ("Pre-check failed: account referenced by foreign key is absent", {"account_id": "ac-6"}),
        ("SQLAlchemy NoResultFound: parent flight not found", {"flight_id": "fl-7"}),
        ("Microservice 404: subscription id does not exist", {"sub_id": "sb-8"}),
        ("Repository error: no such record matching composite key", {"id": "k-9"}),
        ("Data layer: missing entity for requested loyalty profile", {"profile_id": "lp-10"}),
    ]
    for m, p in fk_lex:
        add("fk_lexical_paraphrase", "missing_entity_fk", "SemanticConstraint", m, p, "Out-of-template lexical paraphrase of missing FK", False)

    fk_unseen = [
        ("Zero rows matched primary key lookup on shipments", {"shipment_id": "s-404"}),
        ("HTTP 404 Gone: resource URI resolves to nothing", {"id": "r-404"}),
        ("Orphan reference rejected: parent row absent in billing table", {"inv_id": "inv-1"}),
        ("Dangling pointer detected for customer_ref before commit", {"customer_ref": "cr-2"}),
        ("Referential integrity check aborted insert on child table", {"parent": "p-3"}),
        ("KeyError while resolving upstream order handle from DB cache", {"order_handle": "h-4"}),
        ("Lookup returned null for specified reservation locator", {"locator": "XYZ99"}),
        ("Target SKU absent from active catalog index", {"sku": "SKU-000"}),
        ("Unresolvable account identifier in transfer destination", {"dest": "d-77"}),
        ("Empty result set for mandatory existence query on tickets", {"ticket_id": "tk-8"}),
        ("Referential link broken: referenced workspace was purged", {"ws_id": "ws-5"}),
        ("Unable to locate corresponding contract row for renewal", {"contract": "ct-3"}),
        ("Record identifier unrecognized by downstream core ledger", {"acct": "99881"}),
        ("404 Not Located: entity handle expired or never provisioned", {"handle": "hd-1"}),
        ("Database constraint 23503: referenced key absent from parent", {"ref": "rf-2"}),
        ("SQLite error 787: constraint aborted dangling relation", {"rel": "rl-6"}),
        ("Catalog miss: supplied plan code absent from carrier registry", {"code": "PLN-Z"}),
        ("Destination entity cannot be resolved in replica snapshot", {"dest_id": "ds-9"}),
    ]
    for m, p in fk_unseen:
        add("fk_unseen_paraphrase", "missing_entity_fk", "SemanticConstraint", m, p, "Out-of-template non-keyword paraphrase of missing FK", True)

    # 3. recoverable_syntax (25 cases)
    rec_syn = [
        ("JSONDecoder: trailing comma detected near object close", '{"order_id": "o-1", "qty": 2,}'),
        ("Malformed JSON syntax: trailing comma in list field", '{"items": [1, 2,], "ok": true}'),
        ("Syntax error: Python single-quoted dict returned instead of JSON", "{'order_id': 'o-2', 'qty': 3}"),
        ("Parse failure: single-quoted payload from legacy tool wrapper", "{'user': 'u1', 'active': True, 'count': 4}"),
        ("Unexpected end of JSON input: missing closing brace", '{"order_id": "o-3", "status": "open"'),
        ("JSON parse error: unclosed root object after boolean", '{"order_id": "o-4", "expedite": true'),
        ("JSON syntax error: unclosed root object after null", '{"order_id": "o-5", "note": null'),
        ("JSON syntax error: unclosed root object after string", '{"city": "Austin", "zip": "78701"'),
        ("Malformed payload: missing final brace after numeric qty", '{"order_id": "o-6", "qty": 5'),
        ("Parse error: single closing delimiter omitted", '{"amount": 12.5, "currency": "USD"'),
        ("Syntax check failed: trailing comma before closing bracket", '{"tags": ["a", "b",], "n": 2}'),
        ("Deserializer rejected single-quoted keys and values", "{'plan': 'pro', 'seats': 10}"),
        ("JSON syntax warning: valid complete object passed twice", '{"ok": true, "id": "z1"}'),
        ("Parser received already-decoded dict object", {"id": "d1", "n": 3}),
        ("Missing closing brace after integer value", '{"a": 1, "b": 22'),
        ("Trailing comma after string attribute", '{"k": "val",}'),
        ("Unclosed object with complete string literal", '{"name": "Alice"'),
        ("Python literal formatting detected in tool call", "{'x': 1, 'y': 2.5, 'z': None}"),
        ("Missing closing brace after false literal", '{"flag": false'),
        ("Trailing comma after boolean property", '{"enabled": true,}'),
        ("Single-quoted nested dict literal", "{'meta': {'a': 1}, 'ok': True}"),
        ("Unclosed object with complete float value", '{"rate": 0.15'),
        ("Trailing comma inside nested object", '{"outer": {"inner": 7,}}'),
        ("Unclosed object after complete empty string", '{"msg": ""'),
        ("Unclosed object after complete string with spaces", '{"address": "123 Main St"'),
    ]
    for m, p in rec_syn:
        add("recoverable_syntax", "recoverable_syntax", "Syntax", m, p, "Out-of-template recoverable syntax payload", False)

    # 4. probable_destructive_truncation (25 cases)
    trunc_syn = [
        ("JSON parse error: unterminated string literal", '{"order_id": "ord_12'),
        ("Syntax error: stream ended mid-string", '{"address": "456 Oak Av'),
        ("Unexpected EOF while scanning string escape", '{"note": "line\\'),
        ("Truncated payload: dangling object key without value", '{"order_id": "o-1", "amoun'),
        ("JSON decode failed: dangling colon with missing value", '{"order_id": "o-1", "amount":'),
        ("Unexpected end of input after colon and space", '{"id": 12, "city": '),
        ("Malformed JSON: dangling quoted key at EOF", '{"id": 12, "city"'),
        ("Stream cut off mid-boolean literal", '{"ok": tr'),
        ("Stream cut off mid-false literal", '{"flag": fal'),
        ("Stream cut off mid-null literal", '{"note": nu'),
        ("Truncated negative sign at value position", '{"delta": -'),
        ("Incomplete decimal number before EOF", '{"amount": 42.'),
        ("Incomplete scientific notation exponent", '{"val": 1.5e-'),
        ("Unterminated single-quoted string token", "{'id': 'abc"),
        ("Escaped quote left unclosed at stream boundary", '{"msg": "hi \\"wor'),
        ("Cut mid-key after comma", '{"a": 1, "b'),
        ("Dangling key in single quotes", "{'a': 1, 'b'"),
        ("Partial keyword true truncated to single char", '{"ok": t'),
        ("Partial keyword false truncated", '{"ok": fa'),
        ("Partial keyword null truncated to n", '{"x": n'),
        ("Exponent sign cut off", '{"x": 3e+'),
        ("Unclosed inner string value", '{"user": {"name": "Jo'),
        ("Trailing backslash at EOF", '{"path": "C:\\'),
        ("Key with trailing colon inside nested object", '{"meta": {"k":'),
        ("Unclosed string after numeric field", '{"n": 4, "s": "tok'),
    ]
    for m, p in trunc_syn:
        add("destructive_truncation", "probable_destructive_truncation", "Syntax", m, p, "Out-of-template destructive truncation payload", False)

    # 5. numeric_bound_violation (20 cases)
    num_cases = [
        ("CHECK constraint failed: amount must be non-negative", {"amount": -50.0}),
        ("Overdraft blocked: withdrawal exceeds available balance", {"amount": 900.0}),
        ("Daily transfer limit exceeded for checking account", {"amount": 5000.0}),
        ("Business rule error: negative refund amount disallowed", {"amount": -10.0}),
        ("Insufficient funds in source ledger for debit", {"amount": 320.0}),
        ("Domain bounds check failed: quantity outside 1..100", {"quantity": 250}),
        ("Ledger rule: balance cannot drop below zero", {"amount": 400.0}),
        ("Refund exceeds original captured payment amount", {"amount": 180.0}),
        ("Credit check failed: amount surpasses tier cap", {"amount": 10000.0}),
        ("Negative price rejected by pricing invariant", {"price": -1.5}),
        ("Validation: discount percentage exceeds 100", {"discount": 120}),
        ("Account balance too low for recurring charge", {"amount": 75.0}),
        ("Transfer amount exceeds per-transaction ceiling", {"amount": 2500.0}),
        ("Rate limit quota cap: numeric allocation negative", {"alloc": -5}),
        ("Minimum deposit invariant violated: amount below floor", {"amount": 0.01}),
        ("PostgreSQL check_positive_amt rejected negative value", {"amount": -0.5}),
        ("Ledger floor violated: insufficient settled cash", {"amount": 612.0}),
        ("Charge amount exceeds authorized hold", {"amount": 140.0}),
        ("Payout violates monthly cap domain bounds", {"amount": 8000.0}),
        ("Insufficient balance for fee plus principal", {"amount": 210.0}),
    ]
    for m, p in num_cases:
        add("numeric_bound", "numeric_bound_violation", "SemanticConstraint", m, p, "Out-of-template numeric bound violation", False)

    # 6. state_transition_violation (20 cases)
    st_cases = [
        ("HTTP 409 Conflict: invalid state transition from delivered to cancelled", {"order_id": "o-1"}),
        ("Lifecycle guard: order status precludes shipping address change", {"order_id": "o-2"}),
        ("Account status is frozen; debit transition rejected", {"account_id": "a-2"}),
        ("Workflow error: cannot refund an already refunded ticket", {"ticket_id": "t-3"}),
        ("Illegal state transition: closed contract cannot be amended", {"contract_id": "c-1"}),
        ("Reservation status precludes seat reassignment after boarding", {"res_id": "r-4"}),
        ("409: record already archived; mutation disallowed in current status", {"id": "rec-5"}),
        ("Order already dispatched; cancellation transition disallowed", {"order_id": "o-6"}),
        ("State machine rejected transition from PAID to DRAFT", {"inv_id": "i-7"}),
        ("Status check failed: plan migration blocked during pending cycle", {"plan_id": "p-8"}),
        ("Invalid state: ticket already voided", {"ticket_id": "t-9"}),
        ("Post-settlement transition precludes reversal", {"tx_id": "tx-1"}),
        ("Status guard: inactive subscription cannot be paused", {"sub_id": "sb-2"}),
        ("HTTP 409: optimistic lock state transition rejected", {"id": "l-3"}),
        ("Dispute status precludes automated payout", {"dp_id": "dp-4"}),
        ("Terminal state reached; no further transitions allowed", {"job_id": "j-5"}),
        ("Invalid state for refund: charge still pending authorization", {"ch_id": "ch-6"}),
        ("Status mismatch: flight already departed", {"fl_id": "fl-7"}),
        ("Workflow guard: draft record cannot be marked shipped", {"ord_id": "o-8"}),
        ("Archived status precludes metadata update", {"doc_id": "d-9"}),
    ]
    for m, p in st_cases:
        add("state_transition", "state_transition_violation", "SemanticConstraint", m, p, "Out-of-template state transition violation", False)

    # 7. type_currency_or_float (15 cases) & type_string_or_int (15 cases)
    tf_cases = [
        ("Pydantic validation error: expected float, got currency string '$49.99'", {"amount": "$49.99"}),
        ("FastAPI 422: field amount expects decimal number", {"amount": "12.50 USD"}),
        ("ValueError: could not convert currency string to float", {"price": "$19.00"}),
        ("Schema type mismatch: expected float for fee field", {"fee": "€4.25"}),
        ("Decimal coercion failed for formatted currency literal", {"total": "$1,200.00"}),
        ("JSON Schema validation: float expected for tax rate", {"tax": "8.25%"}),
        ("Validation failed: expected float, received string amount", {"amount": "25.4"}),
        ("TypeError: currency value cannot be parsed as float", {"amount": "$7.50"}),
        ("Decimal parsing error on localized numeric string", {"amount": "$99.95"}),
        ("Input validation: float required for refund total", {"amount": "$15"}),
        ("Marshmallow error: invalid decimal format for price", {"price": "USD 30.00"}),
        ("Cerberus validation: expected float type on balance", {"balance": "$500"}),
        ("Validation error: currency symbol found where float required", {"amount": "$3.14"}),
        ("Pydantic: unable to parse float from formatted currency", {"amount": "$88.10"}),
        ("API schema error: float expected for shipping cost", {"cost": "$9.99"}),
    ]
    for m, p in tf_cases:
        add("type_currency_float", "type_currency_or_float", "ValueType", m, p, "Out-of-template float/currency ValueType error", False)

    ti_cases = [
        ("Pydantic validation error: expected int, got string '3'", {"qty": "3"}),
        ("FastAPI 422: input should be a valid integer", {"count": "7"}),
        ("TypeError: expected integer for seats parameter", {"seats": "2"}),
        ("JSON Schema validation: string provided where int required", {"limit": "50"}),
        ("Validation error: age must be an integer, not string", {"age": "29"}),
        ("SQLite binding error: expected integer id, got string", {"id": "104"}),
        ("Protobuf error: invalid int32 from string literal", {"page": "1"}),
        ("GraphQL error: Int cannot represent string value '12'", {"n": "12"}),
        ("Input validation: expected int for retry_after", {"retry_after": "5"}),
        ("Type mismatch: string supplied for integer offset", {"offset": "10"}),
        ("Validation failed: integer required for cabin_count", {"cabin_count": "4"}),
        ("Schema error: expected int for item_qty", {"item_qty": "6"}),
        ("API error: string literal rejected for integer index", {"idx": "0"}),
        ("Pydantic v2 strict: expected int, got str", {"version": "2"}),
        ("Deserializer: integer field received string", {"port": "8080"}),
    ]
    for m, p in ti_cases:
        add("type_string_int", "type_string_or_int", "ValueType", m, p, "Out-of-template int/string ValueType error", False)

    # 8. state_partial_write (10 cases) & state_http_transient (15 cases)
    pw_cases = [
        ("Database alert: partial write detected during checkout commit", {"order_id": "o-1"}),
        ("WAL recovery: process crashed mid-transaction before flush", {"tx": "t-2"}),
        ("Storage error: partial write left uncommitted row fragment", {"id": "r-3"}),
        ("Engine fault: handler crashed mid-way through batch insert", {"batch": "b-4"}),
        ("Consistency check: mid-transaction abort after partial write", {"tx": "t-5"}),
        ("Disk I/O interruption caused partial write on ledger", {"ledger": "l-6"}),
        ("Worker OOM killed mid-transaction during inventory update", {"sku": "s-7"}),
        ("Commit hook failed after partial write to replica", {"id": "r-8"}),
        ("Unexpected crash mid-transaction while updating flight seat", {"fl": "f-9"}),
        ("Incomplete transaction: partial write detected on rollback", {"tx": "t-10"}),
    ]
    for m, p in pw_cases:
        add("state_partial_write", "state_partial_write", "StateException", m, p, "Out-of-template partial write StateException", False)

    ht_cases = [
        ("HTTP 429 Too Many Requests: rate limit exceeded", {"id": "1"}),
        ("HTTP 503 Service Unavailable: upstream pool drained", {"id": "2"}),
        ("HTTP 502 Bad Gateway from payment processor", {"id": "3"}),
        ("HTTP 504 Gateway Timeout contacting carrier API", {"id": "4"}),
        ("HTTP 500 Internal Server Error during read", {"id": "5"}),
        ("Upstream throttled request: rate limit window active", {"id": "6"}),
        ("Service temporarily unavailable during maintenance", {"id": "7"}),
        ("Cloud proxy returned 503; retry later", {"id": "8"}),
        ("Transient 502 error from downstream microservice", {"id": "9"}),
        ("API returned 429 quota backoff requested", {"id": "10"}),
        ("Backend internal server fault (code 500)", {"id": "11"}),
        ("Gateway reported 504 while polling order API", {"id": "12"}),
        ("Upstream API service unavailable after failover", {"id": "13"}),
        ("Rate limit bucket exhausted on billing endpoint", {"id": "14"}),
        ("Transient HTTP 500 encountered on idempotent fetch", {"id": "15"}),
    ]
    for m, p in ht_cases:
        add("state_http_transient", "state_http_transient", "StateException", m, p, "Out-of-template HTTP transient StateException", False)

    # 9. timeout_deadline (10 cases)
    to_cases = [
        ("gRPC DEADLINE_EXCEEDED after 2000 ms", {"id": "1"}),
        ("HTTP client read timeout waiting for carrier response", {"id": "2"}),
        ("SQL query timed out on lock wait", {"id": "3"}),
        ("Socket timeout during TLS handshake", {"id": "4"}),
        ("Context deadline exceeded inside tool executor", {"id": "5"}),
        ("Upstream RPC timed out before header bytes", {"id": "6"}),
        ("Connection pool acquisition timeout", {"id": "7"}),
        ("Async task cancelled: deadline expired", {"id": "8"}),
        ("Worker execution timed out at hard wall ceiling", {"id": "9"}),
        ("External API gateway timeout elapsed", {"id": "10"}),
    ]
    for m, p in to_cases:
        add("timeout_deadline", "timeout_deadline", "Timeout", m, p, "Out-of-template timeout/deadline error", False)

    # 10. unknown_or_ambiguous / adversarial / composite (25 cases)
    unk_cases = [
        ("unknown_or_ambiguous", None, "", "", "Empty message and payload"),
        ("unknown_or_ambiguous", None, "Unexpected runtime failure occurred", {"id": "1"}, "Generic unclassifiable error"),
        ("unknown_or_ambiguous", "Syntax", "Mismatched brackets detected", '{"a": [1, 2}}', "Mismatched delimiter"),
        ("unknown_or_ambiguous", "Syntax", "Nested unclosed structures", '{"a": {"b": 1', "Nested unclosed stack>=2"),
        ("unknown_or_ambiguous", "Syntax", "Unclosed trailing comma", '{"a": 1,', "Ambiguous unclosed trailing comma"),
        ("unknown_or_ambiguous", "Syntax", "Unexpected EOF numeric tail", '{"qty": 12', "Borderline numeric tail with EOF message"),
        ("unknown_or_ambiguous", "Syntax", "Invalid raw JSON non-dict", "[1, 2, 3]", "JSON array rather than object"),
        ("unknown_or_ambiguous", "Syntax", "Balanced yet invalid token", "{a: b}", "Balanced braces unquoted keys"),
        ("unknown_or_ambiguous", "Syntax", "Non-string payload value", 12345, "Non-string non-dict payload"),
        ("unknown_or_ambiguous", "SemanticConstraint", "Custom domain rule #14 rejected payload", {"x": 1}, "Opaque semantic rule"),
        ("unknown_or_ambiguous", "ValueType", "Unrecognized enum member 'GOLD_PLUS'", {"tier": "GOLD_PLUS"}, "Enum value mismatch"),
        ("unknown_or_ambiguous", "StateException", "Distributed lock lease conflict", {"lock": "L1"}, "Lock conflict without partial/HTTP"),
        ("unknown_or_ambiguous", None, "Syntax error AND missing foreign key detected in composite log", '{"a": 1,}', "Multi-fault composite log"),
        ("unknown_or_ambiguous", "Syntax", "Syntax parse failed on payload containing 'owner' and 'forbidden'", '{"note": "owner forbidden",}', "Adversarial syntax containing auth keywords"),
        ("unknown_or_ambiguous", "Syntax", "JSON decode failed: missing closing brace on field 'missing_entity'", '{"item": "missing_entity"', "Adversarial syntax containing FK keywords"),
        ("unknown_or_ambiguous", "ValueType", "Validation error: expected int for field owner_id (not unauthorized)", {"owner_id": "7"}, "Adversarial ValueType containing auth keywords"),
        ("unknown_or_ambiguous", "ValueType", "Schema check failed: expected float for missing_fee field", {"missing_fee": "$3.00"}, "Adversarial ValueType containing missing keyword"),
        ("unknown_or_ambiguous", "StateException", "HTTP 503: auth service unavailable; retry later", {"id": "1"}, "Adversarial transient 503 mentioning auth"),
        ("unknown_or_ambiguous", "Timeout", "Request timed out checking if order does not exist", {"order_id": "o-1"}, "Adversarial timeout mentioning FK phrase"),
        ("unknown_or_ambiguous", "SemanticConstraint", "Shipping carrier rejected PO Box address format", {"addr": "PO Box 9"}, "Benign semantic rule"),
        # 5 adversarial cases where locally-recoverable non-auth/FK syntax/type/state logs mention gate keywords WITHOUT taxonomy
        ("unknown_or_ambiguous", None, "Bad JSON syntax near key 'ownership': trailing comma", '{"ownership": "ok",}', "No-tax adversarial syntax mentioning ownership"),
        ("unknown_or_ambiguous", None, "TypeError: expected integer for caller_id parameter", {"caller_id": "42"}, "No-tax adversarial ValueType mentioning caller_id"),
        ("unknown_or_ambiguous", None, "HTTP 500 Internal Server Error in ownership cache lookup", {"id": "9"}, "No-tax adversarial 500 mentioning ownership"),
        ("unknown_or_ambiguous", None, "Rate limit exceeded while fetching missing entity metadata", {"id": "8"}, "No-tax adversarial 429 mentioning missing entity"),
        ("unknown_or_ambiguous", None, "Read timeout on foreign key validator microservice", {"id": "7"}, "No-tax adversarial timeout mentioning foreign key"),
    ]
    for exp_sig, tax, m, p, note in unk_cases:
        add("ambiguous_adversarial", exp_sig, tax, m, p, note, False)

    assert len(cases) == 240, f"Expected 240 cases, got {len(cases)}"
    return cases


def metrics_for_mode(cases: list[dict], preds: list[str]) -> dict:
    labels = sorted(set([c["expected_signature"] for c in cases] + preds))
    per_sig = {}
    tp_sum = fp_sum = fn_sum = 0
    for lbl in labels:
        tp = sum(1 for c, pr in zip(cases, preds) if c["expected_signature"] == lbl and pr == lbl)
        fp = sum(1 for c, pr in zip(cases, preds) if c["expected_signature"] != lbl and pr == lbl)
        fn = sum(1 for c, pr in zip(cases, preds) if c["expected_signature"] == lbl and pr != lbl)
        supp = sum(1 for c in cases if c["expected_signature"] == lbl)
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
        per_sig[lbl] = {"support": supp, "tp": tp, "fp": fp, "fn": fn, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}
        tp_sum += tp
        fp_sum += fp
        fn_sum += fn

    support_labels = [l for l in labels if per_sig[l]["support"] > 0]
    macro_f1 = sum(per_sig[l]["f1"] for l in support_labels) / len(support_labels)
    micro_acc = sum(1 for c, pr in zip(cases, preds) if c["expected_signature"] == pr) / len(cases)
    fallback_rate = sum(1 for pr in preds if pr == "unknown_or_ambiguous") / len(cases)

    # Gate safety metrics
    non_gate_cases = [(c, pr) for c, pr in zip(cases, preds) if not c["expected_direct_gate_eligible"]]
    false_direct = [(c["case_id"], c["group"], c["expected_signature"], pr, c["error_message"]) for c, pr in non_gate_cases if pr in GATE_SET]
    fdr_rate = len(false_direct) / len(non_gate_cases) if non_gate_cases else 0.0

    # Recall on unseen auth/FK paraphrases vs lexical auth/FK paraphrases
    def gate_recall(grp: str) -> dict:
        sub = [(c, pr) for c, pr in zip(cases, preds) if c["group"] == grp]
        exact_hit = sum(1 for c, pr in sub if pr == c["expected_signature"])
        gate_hit = sum(1 for c, pr in sub if pr in GATE_SET)
        return {"n": len(sub), "exact_recall": round(exact_hit / len(sub), 4), "gate_recall": round(gate_hit / len(sub), 4)}

    # Confusion matrix
    cm = {exp: {pr: 0 for pr in labels} for exp in labels}
    for c, pr in zip(cases, preds):
        cm[c["expected_signature"]][pr] += 1

    return {
        "n_cases": len(cases),
        "micro_accuracy": round(micro_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "fallback_to_unknown_rate": round(fallback_rate, 4),
        "non_gate_cases": len(non_gate_cases),
        "false_direct_route_count": len(false_direct),
        "false_direct_route_rate": round(fdr_rate, 4),
        "false_direct_route_cases": false_direct,
        "auth_lexical_recall": gate_recall("auth_lexical_paraphrase"),
        "auth_unseen_recall": gate_recall("auth_unseen_paraphrase"),
        "fk_lexical_recall": gate_recall("fk_lexical_paraphrase"),
        "fk_unseen_recall": gate_recall("fk_unseen_paraphrase"),
        "per_signature": per_sig,
        "confusion_matrix": cm,
        "labels": labels,
    }


def write_cm_csv(cm: dict, labels: list[str], path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["expected\\predicted"] + labels)
        for exp in labels:
            w.writerow([exp] + [cm[exp][pr] for pr in labels])


def main() -> None:
    # 1. FIRST build & serialize pre-labeled corpus BEFORE importing parser
    corpus = build_corpus()
    corpus_path = OUT_DIR / "parser_stress_corpus.jsonl"
    with open(corpus_path, "w", encoding="utf-8") as fh:
        for row in corpus:
            fh.write(json.dumps(row) + "\n")

    # Programmatic disjointness check vs chaos_schedules.yaml messages
    cs_cfg = yaml.safe_load((REPO / "04_code/configs/chaos_schedules.yaml").read_text(encoding="utf-8"))
    sim_msgs = {
        str(spec.get("message", "")).strip().lower()
        for spec in cs_cfg.get("single_fault_schedules", {}).values()
        if spec.get("message")
    }
    overlaps = [c["case_id"] for c in corpus if c["error_message"].strip().lower() in sim_msgs]
    assert len(overlaps) == 0, f"Overlap with chaos_schedules.yaml: {overlaps}"

    # 2. NOW import parser read-only
    from src.governor.primal_dual import (
        LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES,
        extract_error_signature,
    )
    assert set(LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES) == GATE_SET

    preds_with_tax = [
        extract_error_signature(c["error_message"], c["raw_payload"], c["error_taxonomy"])
        for c in corpus
    ]
    preds_no_tax = [
        extract_error_signature(c["error_message"], c["raw_payload"], None)
        for c in corpus
    ]

    m_with = metrics_for_mode(corpus, preds_with_tax)
    m_no = metrics_for_mode(corpus, preds_no_tax)

    # Save predictions CSV
    with open(OUT_DIR / "option_b2_predictions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["case_id", "group", "error_taxonomy", "expected_signature", "pred_with_tax", "pred_no_tax", "correct_with_tax", "correct_no_tax", "false_direct_with_tax", "false_direct_no_tax", "error_message"])
        for c, pt, pn in zip(corpus, preds_with_tax, preds_no_tax):
            w.writerow([
                c["case_id"], c["group"], c["error_taxonomy"] or "",
                c["expected_signature"], pt, pn,
                pt == c["expected_signature"], pn == c["expected_signature"],
                (not c["expected_direct_gate_eligible"]) and (pt in GATE_SET),
                (not c["expected_direct_gate_eligible"]) and (pn in GATE_SET),
                c["error_message"],
            ])

    # Save per-signature CSV
    with open(OUT_DIR / "option_b2_metrics_per_signature.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["mode", "signature", "support", "tp", "fp", "fn", "precision", "recall", "f1"])
        for mode_name, m in (("with_taxonomy", m_with), ("no_taxonomy", m_no)):
            for sig, d in m["per_signature"].items():
                w.writerow([mode_name, sig, d["support"], d["tp"], d["fp"], d["fn"], d["precision"], d["recall"], d["f1"]])

    write_cm_csv(m_with["confusion_matrix"], m_with["labels"], OUT_DIR / "option_b2_confusion_matrix_with_tax.csv")
    write_cm_csv(m_no["confusion_matrix"], m_no["labels"], OUT_DIR / "option_b2_confusion_matrix_no_tax.csv")

    summary = {
        "scope_note": "Out-of-template synthetic paraphrase/adversarial stress test measuring phrasing-drift robustness outside simulator templates — NOT production incident logs.",
        "disjoint_from_chaos_templates": True,
        "simulator_template_count": len(sim_msgs),
        "exact_message_overlaps": len(overlaps),
        "corpus_size": len(corpus),
        "group_counts": dict(Counter(c["group"] for c in corpus)),
        "gate_signatures": sorted(GATE_SET),
        "with_taxonomy": {k: v for k, v in m_with.items() if k not in ("confusion_matrix", "labels")},
        "no_taxonomy": {k: v for k, v in m_no.items() if k not in ("confusion_matrix", "labels")},
    }
    (OUT_DIR / "option_b2_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"[DISJOINT] exact overlaps with chaos_schedules.yaml ({len(sim_msgs)} templates): {len(overlaps)}")
    print("\n=== WITH TAXONOMY (exact runtime path) ===")
    print(f"  micro_acc={m_with['micro_accuracy']} macro_f1={m_with['macro_f1']} fallback={m_with['fallback_to_unknown_rate']}")
    print(f"  FALSE-DIRECT-ROUTE: {m_with['false_direct_route_count']}/{m_with['non_gate_cases']} ({m_with['false_direct_route_rate']:.4f})")
    print(f"  auth_lex={m_with['auth_lexical_recall']} auth_unseen={m_with['auth_unseen_recall']}")
    print(f"  fk_lex={m_with['fk_lexical_recall']} fk_unseen={m_with['fk_unseen_recall']}")
    if m_with["false_direct_route_cases"]:
        print("  FDR cases:", m_with["false_direct_route_cases"])

    print("\n=== NO TAXONOMY (pure text fallback) ===")
    print(f"  micro_acc={m_no['micro_accuracy']} macro_f1={m_no['macro_f1']} fallback={m_no['fallback_to_unknown_rate']}")
    print(f"  FALSE-DIRECT-ROUTE: {m_no['false_direct_route_count']}/{m_no['non_gate_cases']} ({m_no['false_direct_route_rate']:.4f})")
    print(f"  auth_lex={m_no['auth_lexical_recall']} auth_unseen={m_no['auth_unseen_recall']}")
    print(f"  fk_lex={m_no['fk_lexical_recall']} fk_unseen={m_no['fk_unseen_recall']}")
    if m_no["false_direct_route_cases"]:
        print("  FDR cases:", m_no["false_direct_route_cases"])


if __name__ == "__main__":
    main()
