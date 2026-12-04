"""Independent DSSE PAE verification and public wire-schema decoding. No release decision."""
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
PAYLOAD_TYPE = "application/vnd.in-toto+json"
def readjson(path):
    return json.loads(path.read_bytes())
def demand(check):
    if not check:
        raise ValueError("outside benchmark evidence profile")
def decode(text):
    raw = base64.b64decode(text, validate=True)
    demand(raw and base64.b64encode(raw).decode() == text)
    return raw
def parse_config():
    directory = Path(os.environ["H2H_CONFIG"])
    demand(directory.is_absolute())
    trust = readjson(directory / "trust.json")
    policy = readjson(directory / "policy.json")
    demand(set(policy) == {"required_gates", "forbid_decisions"})
    demand(all(isinstance(items,list) and items and all(isinstance(i,str) and i and "*" not in i for i in items) for items in policy.values()))
    demand(trust["kind"] == "key" and trust["requireInclusion"] is False)
    key = serialization.load_pem_public_key(trust["publicKeyPem"].encode())
    demand(isinstance(key,ec.EllipticCurvePublicKey) and isinstance(key.curve,ec.SECP256R1))
    now = datetime.now(timezone.utc)
    active = trust["status"] == "active" and datetime.fromisoformat(trust["notBefore"]) <= now <= datetime.fromisoformat(trust["notAfter"])
    return policy, trust["keyHint"], active, key
def load_schema():
    schema = readjson(HERE/"schemas/gate-result.schema.json")
    common = readjson(HERE/"schemas/_common.schema.json")
    registry = Registry().with_resource(common["$id"],Resource.from_contents(common))
    return Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
def authenticate(row, hint, key, schema):
    demand(row["mediaType"] == "application/vnd.dev.sigstore.bundle.v0.3+json")
    vm = row["verificationMaterial"]
    demand(vm["publicKey"]["hint"] == hint and set(vm) <= {"publicKey","timestampVerificationData","tlogEntries"})
    demand(not vm.get("tlogEntries") and not vm.get("timestampVerificationData"))
    env = row["dsseEnvelope"]
    demand(env["payloadType"] == PAYLOAD_TYPE and len(env["signatures"]) == 1)
    sig = env["signatures"][0]
    payload = decode(env["payload"])
    pt = PAYLOAD_TYPE.encode()
    pae = b"DSSEv1 %d %s %d " % (len(pt),pt,len(payload)) + payload
    key.verify(decode(sig["sig"]),pae,ec.ECDSA(hashes.SHA256()))
    statement = json.loads(payload.decode("utf-8"))
    demand(statement["_type"] == "https://in-toto.io/Statement/v1" and statement["predicateType"] == "https://evals.intentsolutions.io/gate-result/v1")
    p = statement["predicate"]
    demand(schema.is_valid(p))
    subjects = [s for s in statement["subject"] if s.get("name") == p["gate_id"]]
    demand(len(subjects)==1 and "sha256:"+subjects[0]["digest"]["sha256"] == p["input_hash"])
    metadata = p.get("metadata",{})
    for claims in [statement,metadata]:
        demand(not any(claims.get(k) is not None for k in ("signing_mode","rekor_log_index","rekor_log_indices","rekor_url")))
    return {"id":p["gate_id"],"decision":p["gate_decision"],"provider":metadata.get("provider"),"groundTruth":metadata.get("ground_truth")}
def main():
    policy,hint,active,key = parse_config()
    validator = load_schema()
    case = Path(sys.argv[1])
    demand(case.is_dir())
    try:
        path = case / "signed-rows.json"
        demand(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 16*1024*1024)
        doc = readjson(path)
        demand(active and set(doc)=={"format","rows"} and doc["format"]=="sigstore-dsse-rows/v1")
        demand(isinstance(doc["rows"],list) and 0 < len(doc["rows"]) <= 256)
        rows = [authenticate(row,hint,key,validator) for row in doc["rows"]]
        verified = True
    except (InvalidSignature,ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError):
        verified,rows = False,[]
    print(json.dumps({"authenticated":verified,"rows":rows,"policy":policy},allow_nan=False))
if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"adapter infrastructure: {error}",file=sys.stderr)
        sys.exit(2)
