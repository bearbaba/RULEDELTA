# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import json
import hashlib

RANK = {"DENY": 0, "REVIEW": 1, "ALLOW": 2}

def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)

def digest(value):
    return hashlib.sha256(encode(value).encode("utf-8")).hexdigest()

@gl.contract_interface
class RegistryAPI:
    class View:
        def get_protocol_version(self) -> str: ...
        def get_policy(self, policy_id: str) -> str: ...
        def get_proposal(self, proposal_id: str) -> str: ...
        def get_report(self, proposal_id: str) -> str: ...
    class Write:
        pass

class PolicyActivationGate(gl.Contract):
    registry: Address
    active: TreeMap[str, str]
    versions: TreeMap[str, str]
    receipts: TreeMap[str, str]

    def __init__(self, registry_address: str):
        self.registry = Address(registry_address)
        if self.registry.as_hex.lower() == "0x" + "0" * 40:
            raise Exception("nonzero registry required")

    def _api(self):
        api = RegistryAPI(self.registry).view()
        if api.get_protocol_version() != "ruledelta-registry-v1":
            raise Exception("incompatible registry")
        return api

    def _policy(self, api, policy_id):
        policy = json.loads(api.get_policy(policy_id))
        owner = gl.message.sender_address.as_hex.lower()
        if (policy.get("owner") != owner or policy.get("policy_id") != policy_id
                or policy_id != digest(["ruledelta:v1:policy", owner, policy["name"]])
                or policy.get("suite_hash") != digest(policy["suite"])
                or policy.get("genesis_hash") != digest(policy["genesis_policy"])):
            raise Exception("invalid policy or unauthorized")
        return policy

    @gl.public.view
    def get_bindings(self) -> str:
        return encode({"registry": self.registry.as_hex.lower(), "version": "ruledelta-gate-v1"})

    @gl.public.view
    def get_active(self, policy_id: str) -> str:
        return self.active.get(policy_id, "{}")

    @gl.public.view
    def get_version(self, policy_id: str, revision: u32) -> str:
        return self.versions.get(policy_id + ":" + str(int(revision)), "{}")

    @gl.public.view
    def get_activation(self, proposal_id: str) -> str:
        return self.receipts.get(proposal_id, "{}")

    @gl.public.write
    def initialize(self, policy_id: str) -> None:
        if policy_id in self.active:
            raise Exception("already initialized")
        policy = self._policy(self._api(), policy_id)
        state = {"policy_id": policy_id, "owner": policy["owner"], "revision": 0,
                 "active_policy": policy["genesis_policy"], "policy_hash": policy["genesis_hash"],
                 "suite_hash": policy["suite_hash"], "report_hash": ""}
        self.active[policy_id] = encode(state)
        self.versions[policy_id + ":0"] = encode(state)

    @gl.public.write
    def activate(self, policy_id: str, proposal_id: str, expected_report_hash: str) -> None:
        if proposal_id in self.receipts:
            raise Exception("already activated")
        api = self._api()
        policy = self._policy(api, policy_id)
        state = json.loads(self.active.get(policy_id, "{}"))
        if state.get("owner") != policy["owner"] or state.get("suite_hash") != policy["suite_hash"]:
            raise Exception("initialize policy first")
        p = json.loads(api.get_proposal(proposal_id))
        r = json.loads(api.get_report(proposal_id))
        if (p.get("policy_id") != policy_id or p.get("proposal_id") != proposal_id
                or p.get("base_revision") != state["revision"]
                or p.get("baseline_hash") != state["policy_hash"]
                or p.get("suite_hash") != state["suite_hash"]
                or digest(p["baseline"]) != p["baseline_hash"]
                or digest(p["candidate"]) != p["candidate_hash"]
                or proposal_id != digest(["ruledelta:v1:proposal", policy_id, state["revision"],
                                          p["baseline_hash"], p["candidate_hash"]])):
            raise Exception("stale or invalid proposal")
        if (r.get("version") != "ruledelta-registry-v1" or r.get("report_hash") != expected_report_hash
                or r.get("proposal_id") != proposal_id or r.get("policy_id") != policy_id
                or any(r.get(k) != p[k] for k in ("base_revision", "baseline_hash", "candidate_hash", "suite_hash"))
                or r.get("status") != p.get("status") or r.get("status") not in ("COMPATIBLE", "RESTRICTIVE")):
            raise Exception("activation denied")
        payload = dict(r)
        if payload.pop("report_hash", None) != digest(payload):
            raise Exception("invalid report digest")
        rows = r["rows"]
        suite = policy["suite"]
        if len(rows) != len(suite):
            raise Exception("incomplete report")
        restrictive = False
        for row, scenario in zip(rows, suite):
            old, new, ceiling = row["baseline"], row["candidate"], scenario["ceiling"]
            if (row["scenario_id"] != scenario["id"] or row["ceiling"] != ceiling
                    or old not in RANK or new not in RANK
                    or RANK[new] > RANK[ceiling] or RANK[new] > RANK[old]):
                raise Exception("unsafe scenario")
            change = "RESTRICTIVE" if RANK[new] < RANK[old] else "UNCHANGED"
            if row["change"] != change:
                raise Exception("invalid scenario change")
            restrictive = restrictive or change == "RESTRICTIVE"
        if r["status"] != ("RESTRICTIVE" if restrictive else "COMPATIBLE"):
            raise Exception("invalid report status")
        revision = state["revision"] + 1
        state["revision"] = revision
        state["active_policy"] = p["candidate"]
        state["policy_hash"] = p["candidate_hash"]
        state["report_hash"] = expected_report_hash
        receipt = {"registry": self.registry.as_hex.lower(), "policy_id": policy_id, "proposal_id": proposal_id,
                   "revision": revision, "report_hash": expected_report_hash, "policy_hash": state["policy_hash"],
                   "status": "ACTIVATED"}
        receipt["receipt_hash"] = digest(receipt)
        self.active[policy_id] = encode(state)
        self.versions[policy_id + ":" + str(revision)] = encode(state)
        self.receipts[proposal_id] = encode(receipt)
