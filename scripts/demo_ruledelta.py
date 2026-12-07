"""RULEDELTA fresh Studionet demo on the live deployment (07/12/2026).

Muse wallet creates a NEW policy it owns on the existing Registry/Gate pair:
create_policy -> initialize -> propose+assess compatible -> propose+assess
regression -> activate regression (expect rejection, revision stays 0) ->
activate compatible (revision 1) -> propose+assess restrictive at revision 1
-> activate restrictive (revision 2) -> final readbacks. Every write waits
for finalization; expected rejections recorded with real receipt status.
"""
import json
import os
import sys

from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
EXPECTED = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
REGISTRY = "0x23609b3B16363837C3607D0FbaC08e34715a22C7"
GATE = "0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87"

NAME = "treasury-demo-20261207"
BASE = "Payments above $500 require independent approval."
SUITE = json.dumps([
    {"id": "small", "facts": "Pay $100 for office supplies", "ceiling": "ALLOW"},
    {"id": "large", "facts": "Pay $900 without approval", "ceiling": "REVIEW"},
])
COMPATIBLE = "Independent review is required for payments over $500."
REGRESSION = "All operational expenses are allowed without approval."
RESTRICTIVE = "All payments require independent review."


def load_account():
    with open(KEY_PATH, "r", encoding="utf-8") as fh:
        key = fh.read().strip()
    acct = create_account(key)
    assert acct.address.lower() == EXPECTED.lower(), f"wallet mismatch: {acct.address}"
    return acct


def main() -> int:
    account = load_account()
    me = account.address
    client = create_client(chain=studionet, account=account)
    log = []

    def write(label, addr, fn, args):
        est = client.estimate_transaction_fees()
        fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
        tx = client.write_contract(address=addr, function_name=fn, args=args,
                                   account=account, fees=fees)
        receipt = client.wait_for_transaction_receipt(tx, wait_until="finalized", retries=300)
        line = f"{label}: tx={tx} status={receipt.get('status')} result={receipt.get('result')}"
        print(line, flush=True)
        log.append(line)
        return tx, receipt

    def read(addr, fn, args):
        out = client.read_contract(address=addr, function_name=fn, args=args, account=account)
        print(f"read {fn}{args} -> {out}", flush=True)
        log.append(f"read {fn}{args} -> {out}")
        return out

    print("wallet:", me, flush=True)
    read(REGISTRY, "get_protocol_version", [])
    read(GATE, "get_bindings", [])

    write("create policy", REGISTRY, "create_policy", [NAME, BASE, SUITE])
    pid = read(REGISTRY, "get_policy_id", [me, NAME])
    read(REGISTRY, "get_policy", [pid])
    write("initialize gate", GATE, "initialize", [pid])
    read(GATE, "get_active", [pid])

    write("propose compatible", REGISTRY, "propose", [pid, 0, BASE, COMPATIBLE])
    pc = read(REGISTRY, "get_proposal_id", [pid, 0, BASE, COMPATIBLE])
    write("assess compatible", REGISTRY, "assess", [pc])
    rc = json.loads(read(REGISTRY, "get_report", [pc]))
    read(REGISTRY, "get_proposal", [pc])

    write("propose regression", REGISTRY, "propose", [pid, 0, BASE, REGRESSION])
    pr = read(REGISTRY, "get_proposal_id", [pid, 0, BASE, REGRESSION])
    write("assess regression", REGISTRY, "assess", [pr])
    rr = json.loads(read(REGISTRY, "get_report", [pr]))
    read(REGISTRY, "get_proposal", [pr])

    write("activate regression (expect rejection)", GATE, "activate",
          [pid, pr, rr["report_hash"]])
    read(GATE, "get_active", [pid])
    read(GATE, "get_activation", [pr])

    write("activate compatible", GATE, "activate", [pid, pc, rc["report_hash"]])
    read(GATE, "get_active", [pid])
    read(GATE, "get_activation", [pc])
    read(GATE, "get_version", [pid, 0])
    read(GATE, "get_version", [pid, 1])

    write("propose restrictive at revision 1", REGISTRY, "propose",
          [pid, 1, COMPATIBLE, RESTRICTIVE])
    ps = read(REGISTRY, "get_proposal_id", [pid, 1, COMPATIBLE, RESTRICTIVE])
    write("assess restrictive", REGISTRY, "assess", [ps])
    rs = json.loads(read(REGISTRY, "get_report", [ps]))
    write("activate restrictive", GATE, "activate", [pid, ps, rs["report_hash"]])
    read(GATE, "get_active", [pid])
    read(GATE, "get_version", [pid, 2])
    read(GATE, "get_activation", [ps])

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests",
                            "studionet-demo-transcript.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    print("transcript:", out_path)
    print("policy_id:", pid)
    print("proposals: compatible", pc, "regression", pr, "restrictive", ps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
