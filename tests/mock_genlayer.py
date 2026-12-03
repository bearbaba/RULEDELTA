"""Local state-machine harness. No GenVM or LLM is used."""
import importlib.util
import sys
import types
from pathlib import Path
from copy import deepcopy

class Address:
    def __init__(self, value):
        self.as_hex = value.lower()

class Return:
    def __init__(self, calldata):
        self.calldata = calldata

def load(filename):
    gl = types.SimpleNamespace()
    gl.registry_target = None
    gl.contract_interface = lambda cls: lambda address: types.SimpleNamespace(view=lambda: gl.registry_target)
    gl.Contract = object
    gl.public = types.SimpleNamespace(view=lambda f: f, write=lambda f: f)
    gl.message = types.SimpleNamespace(sender_address=Address("0x"+"1"*40))
    gl.nondet = types.SimpleNamespace()
    gl.vm = types.SimpleNamespace(Return=Return)
    def run(leader, validator):
        result = leader()
        if not validator(Return(deepcopy(result))):
            raise RuntimeError("mock consensus disagreement")
        return result
    gl.vm.run_nondet_unsafe = run
    module = types.ModuleType("genlayer")
    module.gl, module.TreeMap, module.Address, module.u32 = gl, dict, Address, int
    sys.modules["genlayer"] = module
    spec = importlib.util.spec_from_file_location("subject", Path(__file__).resolve().parents[1]/"contracts"/filename)
    subject = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(subject)
    return subject, gl

def instance(cls, *args):
    obj = cls(*args)
    for name in cls.__annotations__:
        if not hasattr(obj, name):
            setattr(obj, name, {})
    return obj

def answers(gl, *items):
    seq = iter(items)
    gl.nondet.exec_prompt = lambda *a, **kw: deepcopy(next(seq))
