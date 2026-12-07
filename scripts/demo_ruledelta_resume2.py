"""RULEDELTA demo resume 2.

The first regression candidate ("All operational expenses are allowed without
approval.") produced MAJORITY_DISAGREE on 5 assess attempts (validators split
on label vectors; execution SUCCESS, no report, proposal stays PROPOSED) —
recorded as live disagreement-handling evidence. This run proposes a clearer
regression candidate at revision 0 and completes the flow: assess regression
-> activate regression (expect rejection) -> activate compatible -> restrictive
at revision 1 -> final readbacks.
"""
import json
import os
import sys
import time

from genlayer_py import create_account, create_client
from genlayer_py.chains import studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
EXPECTED = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
REGISTRY = "0x23609b3B16363837C3607D0FbaC08e34715a22C7"
GATE = "0x20816fb56E6AE04FcC6640e046CfE6BE75eE6A87"
PID = "1954db9cfc6c5b09957f061e407b8287d2b5e89d9dab21e27aeefd1d0fdf6e30"
PC = "e6089464edc3dcf5cb2f382b08b5c85be7b5eea3fabf023c6cebbb51a3852842"
BASE = "Payments above $500 require independent approval."
COMPATIBLE = "Independent review is required for payments over $500."
REGRESSION2 = "Payments of any amount are allowed without approval."
RESTRICTIVE = "All payments require independent review."


def load_account():
    with open(KEY_PATH, "r", encoding="utf-8") as fh:
        key = fh.read().strip()
    acct = create_account(key)
    assert acct.address.lower() == EXPECTED.lower(), f"wallet mismatch: {acct.address}"
    return acct


def main() -> int:
    account = load_account()
    client = create_client(chain=studionet, account=account)
    log = ["RESUME 2: first regression candidate assess x5 = MAJORITY_DISAGREE "
           "(e.g. tx 0xb79d87cf9cbd5fc1948cfb9a653a57e3a83ed0d3aa172288f6d2266cabbbce7a; "
           "no report written, proposal bb175e02... stays PROPOSED)"]

    def wait_final(tx):
        for attempt in range(12):
            try:
                return client.wait_for_transaction_receipt(tx, wait_until="finalized", retries=300)
            except Exception as e:
                print(f"wait retry {attempt+1} for {tx}: {str(e)[:120]}", flush=True)
                time.sleep(10)
        raise RuntimeError(f"could not confirm finalization of {tx}")

    def write(label, addr, fn, args):
        est = client.estimate_transaction_fees()
        fees = {"distribution": est["distribution"], "feeValue": est["feeValue"]}
        tx = client.write_contract(address=addr, function_name=fn, args=args,
                                   account=account, fees=fees)
        receipt = wait_final(tx)
        line = f"{label}: tx={tx} status={receipt.get('status')} result={receipt.get('result')}"
        print(line, flush=True)
        log.append(line)
        return tx, receipt

    def read(addr, fn, args):
        out = client.read_contract(address=addr, function_name=fn, args=args, account=account)
        print(f"read {fn}{args} -> {out}", flush=True)
        log.append(f"read {fn}{args} -> {out}")
        return out

    def assess_until_report(pid_proposal, label):
        for attempt in range(1, 5):
            write(f"{label} assess attempt {attempt}", REGISTRY, "assess", [pid_proposal])
            rep = read(REGISTRY, "get_report", [pid_proposal])
            if rep and rep != "{}":
                return json.loads(rep)
            time.sleep(5)
        raise RuntimeError(f"{label}: no report after 4 assess attempts")

    rc = json.loads(read(REGISTRY, "get_report", [PC]))
    write("propose regression (clear candidate)", REGISTRY, "propose",
          [PID, 0, BASE, REGRESSION2])
    pr = read(REGISTRY, "get_proposal_id", [PID, 0, BASE, REGRESSION2])
    rr = assess_until_report(pr, "regression")
    read(REGISTRY, "get_proposal", [pr])

    write("activate regression (expect rejection)", GATE, "activate",
          [PID, pr, rr["report_hash"]])
    read(GATE, "get_active", [PID])
    read(GATE, "get_activation", [pr])

    write("activate compatible", GATE, "activate", [PID, PC, rc["report_hash"]])
    read(GATE, "get_active", [PID])
    read(GATE, "get_activation", [PC])
    read(GATE, "get_version", [PID, 0])
    read(GATE, "get_version", [PID, 1])

    write("propose restrictive at revision 1", REGISTRY, "propose",
          [PID, 1, COMPATIBLE, RESTRICTIVE])
    ps = read(REGISTRY, "get_proposal_id", [PID, 1, COMPATIBLE, RESTRICTIVE])
    rs = assess_until_report(ps, "restrictive")
    read(REGISTRY, "get_proposal", [ps])
    write("activate restrictive", GATE, "activate", [PID, ps, rs["report_hash"]])
    read(GATE, "get_active", [PID])
    read(GATE, "get_version", [PID, 2])
    read(GATE, "get_activation", [ps])

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests",
                            "studionet-demo-transcript.txt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    print("transcript:", out_path)
    print("proposals: compatible", PC, "regression", pr, "restrictive", ps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
