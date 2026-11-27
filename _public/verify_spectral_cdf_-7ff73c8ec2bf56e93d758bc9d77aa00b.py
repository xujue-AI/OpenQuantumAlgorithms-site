#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded saved spectral-CDF replay; independent pins precede science imports.

Staged reader: the coordinator must supply an accepted CORE_SHA256 before
captured science can execute. No RNG, packet capture, optimizer, synthesis,
QDK, GPU, notebook kernel or hardware experiment is run by this reader.
The source/input guards and literal primitives reuse this project's MIT
saved-reader infrastructure; CDF laws, signed recovery and accounting have
separate checks. Local elapsed guards are not process-supervision proof.
"""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse,ast,hashlib,importlib.metadata,io,json,math,os,re,stat,struct,time,types,zipfile,zlib
from collections import Counter
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path,PurePosixPath

MAX_FILES=4096
MAX_TOTAL_BYTES=32*1024*1024
MAX_MEMBER_BYTES=4*1024*1024
MAX_CODE_BYTES=256*1024
MAX_DEPTH=8
MAX_OPERATIONS=20_000
CORE_SHA256="987ef55dd2e93914804644c4d34dad46c0e8ba0a4b976f8d71c34f9433c6f1da"
ACCESS_SHA256="5f0adf67108d667653a6c246bad3fa8b699e884c487b9e510d7d923c3ae96845"
PHASE_SHA256="2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a"
LOCKED_VERSIONS={"qiskit":"2.6.2","numpy":"2.5.4","scipy":"1.18.1","matplotlib":"3.11.2"}
_SHA=re.compile(r"[0-9a-f]{64}\Z")
SOURCE_FILES=frozenset({"src/openquantum/__init__.py","src/openquantum/grover.py","src/openquantum/qcels.py",
 "src/openquantum/phase_safe_qasm.py","src/openquantum/spectral_cdf.py","scripts/generate_spectral_cdf.py",
 "scripts/verify_spectral_cdf_saved.py","tests/test_spectral_cdf.py","tests/test_spectral_cdf_saved.py",
 "notebooks/spectral_cdf.ipynb","references/spectral-cdf.bib","requirements-lock.txt","pyproject.toml","LICENSE"})
CODE_FILES=frozenset("code/"+name for name in SOURCE_FILES)
ROOT_FILES=frozenset({"README.md","study.json","kernel.json.gz","coefficients.json.gz","summary.md","circuit.svg",
 "circuit-figure.json","modes.svg","cdf.svg","host-timing.json","scaling.json.gz","demo/source-classes.json.gz"})
CAPS={"degree":256,"integer_bits":32768,"live_integer_bits":16777216,"laurent_updates":200000,
 "arithmetic_actions":1000000,"bit_work":17592186044416,"pi_bits":128,"pi_terms":256,"mass_bits":8192,
 "cell_bits":128,"batch_samples":65536,"batches":257,"total_pairs":2097152,"search_steps":12,
 "query_terms":16777216,"dense_data":4,"dense_classes":1024,"evaluation_chunk":4096,
 "trial_primitives":20000,"schedule_primitives":200000}
PROFILES=("original_batch_majority","full_tree_conditional")
PREFIXES={"original_batch_majority":"original","full_tree_conditional":"conditional"}
RATIONAL_KEYS=frozenset({"numerator_hex","denominator_hex","numerator_bits","denominator_bits","float"})
DRAW_KEYS=frozenset({"pair_index","used_bits","prefix_hex","comparison_count","X_uniform_hex","Y_uniform_hex"})
ABORT_DRAW_KEYS=frozenset({"pair_index","used_bits","prefix_hex","comparison_count","status"})
DRAW_STRUCT=struct.Struct("<hbbBHQQQQ")
GZIP_HEADER=bytes.fromhex("1f8b08000000000002ff")
COMPRESSED_JSON_FILES=frozenset({"kernel.json.gz","coefficients.json.gz","demo/source-classes.json.gz",
    "original/results.json.gz","conditional/results.json.gz","scaling.json.gz",
    *(f"scaling/n{n}/source-classes.json.gz" for n in (1,2,4,8,16,32))})
_FALSE_FLAGS=frozenset({"hardware_execution","hardware_confidence_claimed","physical_estimation_executed",
 "formalization_reproduced","formal_certificate","source_commit_certificate","source_theorem_transferred",
 "source_adaptive_theorem_transferred","source_adaptive_theorem_transferred","source_theorem_transferred",
 "uniform_numeric_premises_proved","uniform_numeric_premises_formally_proved","uniform_numeric_premises_formally_certified",
 "uniform_numeric_and_iid_premises_proved","guaranteed_return_or_hardware_confidence","source_uniform_numeric_error_certified",
 "formal_numeric_premises_proved","formal_or_uniform_numeric_proof","uniform_numeric_error_proved",
 "uniform_evaluation_error_proved","hardware_or_formal_confidence","guaranteed_return_certificate",
 "finite_localization_or_hardware_certificate","finite_rng_iid_formally_certified","completion_conditioned_law_claimed_iid",
 "class_cache_discounts_quantum_work","full_repeated_schedule_materialized","full_repeated_qasm_emitted",
 "arbitrary_rotation_synthesis_executed","wider_inference_simulation_performed","fixed_accuracy_success_validated",
 "general_interacting_access_implemented","literal_irrational_source_sampler","counts_reduced_to_fit_caps",
 "reference_used_by_decoder","decoder_input","modulus_used","estimates_clipped","whole_environment_attested",
 "hardware_runtime_measured","whole_invocation_timing_claimed","upstream_author_code_adopted","publication_ready",
 "pointwise_clipped","preflight_certifies_final_compressed_size","packet_cap_is_peak_RAM_claim"})

def require(condition, message):
    if not condition:raise ValueError(message)

def is_sha(value):
    return type(value) is str and _SHA.fullmatch(value) is not None

def integer(value, label, low=0, high=200_000_000):
    require(type(value) is int and low <= value <= high,f"{label} must be a bounded integer")
    return value

def finite(value, label):
    require(type(value) in (int,float) and not isinstance(value,bool),f"{label} must be a real number")
    try: result=float(value)
    except (OverflowError,ValueError,TypeError) as error: raise ValueError(f"{label} must be finite") from error
    require(math.isfinite(result),f"{label} must be finite")
    return result

def keys(value, expected, label):
    require(type(value) is dict and set(value)==set(expected),f"{label} has unexpected or missing fields")

def _unique_pairs(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,"JSON contains duplicate keys")
        result[key]=value
    return result

def _file_id(value):
    return (value.st_dev,value.st_ino,value.st_mode,value.st_nlink,value.st_size,value.st_mtime_ns,value.st_ctime_ns)

def _parents(path):
    identities={}
    for parent in [path]+list(path.parents):
        value=parent.lstat()
        require(stat.S_ISDIR(value.st_mode),"Packet ancestry must consist of ordinary directories")
        identities[parent]=(value.st_dev,value.st_ino,value.st_mode)
    return identities

def _recheck_parents(identities):
    for parent,expected in identities.items():
        actual=parent.lstat()
        require(stat.S_ISDIR(actual.st_mode) and (actual.st_dev,actual.st_ino,actual.st_mode)==expected,
                "Packet ancestry changed during bounded read")

def read_regular(path, cap):
    parents=_parents(path.parent)
    before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<=cap,"Member must be bounded regular unlinked data")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
    try:
        require(_file_id(os.fstat(fd))==_file_id(before),"Member changed while opening")
        chunks=[];used=0
        while True:
            chunk=os.read(fd,min(65536,cap+1-used))
            if not chunk:break
            chunks.append(chunk);used+=len(chunk)
            require(used<=cap,"Member exceeds read cap")
        require(_file_id(os.fstat(fd))==_file_id(before),"Member changed while reading")
    finally:os.close(fd)
    require(_file_id(path.lstat())==_file_id(before),"Member identity changed after read")
    _recheck_parents(parents)
    return b"".join(chunks)

class Budget:
    def __init__(self, seconds):
        require(type(seconds) in (int,float) and not isinstance(seconds,bool) and 0<seconds<=60,"Local seconds cap must be in (0,60]")
        self.started=time.monotonic();self.seconds=seconds
    def check(self):
        if time.monotonic()-self.started>self.seconds:raise TimeoutError("Saved replay exceeded its local elapsed guard")

def _literal(record,module):
    from qiskit import QuantumCircuit
    keys(record,{"qubits","clbits","global_phase","operations"},"literal source")
    qubits=integer(record["qubits"],"source width",2,33)
    require(type(record["clbits"]) is int and record["clbits"]==1,"One readout register required")
    operations=record["operations"]
    require(type(operations) is list and 1<=len(operations)<=MAX_OPERATIONS,"Source operation cap changed")
    circuit=QuantumCircuit(qubits,1);circuit.global_phase=finite(record["global_phase"],"global phase")
    signatures=[];resets=set();measurements=0
    for index,op in enumerate(operations):
        keys(op,{"name","parameters","qubits","clbits"},"literal operation")
        name=op["name"]
        require(name in {"reset","measure","h","x","p","ry","rz","cx"},"Unexpected source primitive")
        require(type(op["parameters"]) is list and type(op["qubits"]) is list and type(op["clbits"]) is list,"Malformed operation arrays")
        params=[finite(x,"gate parameter") for x in op["parameters"]]
        wires=[integer(x,"qubit index",0,qubits-1) for x in op["qubits"]]
        bits=[integer(x,"readout index",0,0) for x in op["clbits"]]
        require(len(set(wires))==len(wires),"Duplicate operand")
        if name=="reset":
            require(not params and len(wires)==1 and not bits and wires[0] not in resets,"Invalid or repeated reset")
            require(not any(wires[0] in previous[2] for previous in signatures),"Reset occurs after first use")
            circuit.reset(wires[0]);resets.add(wires[0])
        else:
            require(all(w in resets for w in wires),"Source uses an unreset wire")
            if name=="measure":
                require(index==len(operations)-1 and not params and wires==[0] and bits==[0],"Readout must be terminal ancillary measurement")
                circuit.measure(0,0);measurements+=1
            else:
                require(not bits,"Unitary has classical operands")
                require(len(wires)==(2 if name=="cx" else 1),"Wrong gate arity")
                require(len(params)==(1 if name in {"p","ry","rz"} else 0),"Wrong parameter arity")
                getattr(circuit,name)(*params,*wires)
        signatures.append((name,tuple(params),tuple(wires),tuple(bits)))
    require(len(resets)==qubits and measurements==1,"Reset/readout accounting incomplete")
    return circuit,signatures

def _signature(circuit):
    return [(op.operation.name,tuple(float(x) for x in op.operation.params),
             tuple(circuit.find_bit(q).index for q in op.qubits),
             tuple(circuit.find_bit(c).index for c in op.clbits)) for op in circuit.data]

def _whole_phase(actual, expected):
    difference=float(actual.global_phase)-float(expected.global_phase)
    require(abs(complex(math.cos(difference),math.sin(difference))-1)<=1e-12,
            "Whole scalar phase changed; no fitted phase is allowed")

def literal_depth(record):
    counters=[0]*(record["qubits"]+record["clbits"])
    for op in record["operations"]:
        wires=op["qubits"]+[record["qubits"]+bit for bit in op["clbits"]]
        level=1+max(counters[wire] for wire in wires)
        for wire in wires:counters[wire]=level
    return max(counters)

def literal_matrix(record,*,protocol=False):
    """Independent primitive word; full phase is retained, resets proved separately."""
    import numpy as np
    require(record["qubits"]<=5,"Dense literal operator exceeds the small-source cap")
    size=1<<record["qubits"];matrix=np.eye(size,dtype=complex);words=np.arange(size)
    for op in record["operations"]:
        name=op["name"]
        if name in ("reset","measure"):continue
        wire=op["qubits"][0]
        if name=="cx":
            target=op["qubits"][1];permutation=words^(((words>>wire)&1)<<target)
            matrix=matrix[permutation,:];continue
        if name=="crz" and protocol:
            target=op["qubits"][1];angle=op["parameters"][0];phases=np.ones(size,complex)
            controlled=(words&(1<<wire))!=0
            phases[controlled]=np.exp(.5j*angle*(2*((words[controlled]>>target)&1)-1))
            matrix=phases[:,None]*matrix;continue
        if name=="h":gate=np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
        elif name=="x":gate=np.array([[0,1],[1,0]],complex)
        elif name=="s" and protocol:gate=np.diag([1,1j])
        elif name=="sdg" and protocol:gate=np.diag([1,-1j])
        else:
            angle=op["parameters"][0]
            if name=="p":gate=np.diag([1,np.exp(1j*angle)])
            elif name=="rz":gate=np.diag([np.exp(-.5j*angle),np.exp(.5j*angle)])
            elif name=="ry":
                c,s=math.cos(angle/2),math.sin(angle/2);gate=np.array([[c,-s],[s,c]],complex)
            else:raise ValueError("Unsupported literal matrix primitive")
        zero=words[(words&(1<<wire))==0];one=zero|(1<<wire)
        first,second=matrix[zero,:].copy(),matrix[one,:].copy()
        matrix[zero,:]=gate[0,0]*first+gate[0,1]*second
        matrix[one,:]=gate[1,0]*first+gate[1,1]*second
    return np.exp(1j*record["global_phase"])*matrix


def _name(name):
    require(type(name) is str and 0<len(name)<=250 and re.fullmatch(r"[A-Za-z0-9_./+\-]+",name),"Unsafe member name")
    path=PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix()==name and all(p not in (".","..","") for p in path.parts),"Aliased member path")
    require(len(path.parts)<=MAX_DEPTH,"Member path exceeds depth cap")
    return name


def _allowed(name):
    if name in ROOT_FILES or name in CODE_FILES:return True
    if re.fullmatch(r"demo/circuits/mode-[+-][0-9]{3}-[XY]\.(?:json|qasm)",name):return True
    if re.fullmatch(r"(?:original|conditional)/(?:results\.json\.gz|(?:resources|dataset-index)\.json)",name):return True
    if re.fullmatch(r"(?:original|conditional)/data/batch-[0-9]{4}\.bin\.gz",name):return True
    return bool(re.fullmatch(r"scaling/n(?:1|2|4|8|16|32)/(?:source-classes\.json\.gz|source-only-[XY]\.(?:json|qasm))",name))


def bigint(text,label,max_bits=32768,*,nonnegative=False):
    integer(max_bits,"hex bit cap",0,CAPS["integer_bits"])
    require(type(text) is str and len(text)<=3+(max_bits+3)//4,label+" exceeds bounded hexadecimal text")
    match=re.fullmatch(r"(-?)0x(0|[1-9a-f][0-9a-f]*)",text)
    require(match is not None,label+" is not canonical Python hexadecimal")
    negative,digits=match.groups()
    predicted=0 if digits=="0" else 4*(len(digits)-1)+int(digits[0],16).bit_length()
    require(predicted<=max_bits and not(negative and (nonnegative or digits=="0")),label+" sign/bit bound changed")
    value=int(text,16)
    require(abs(value).bit_length()==predicted and hex(value)==text,label+" hexadecimal alias")
    return value


def rational(value,label,max_bits=32768):
    keys(value,RATIONAL_KEYS,label+" rational")
    n=bigint(value["numerator_hex"],label+" numerator",max_bits)
    d=bigint(value["denominator_hex"],label+" denominator",max_bits,nonnegative=True)
    require(d>0 and math.gcd(n,d)==1,label+" must be reduced with a positive denominator")
    require(integer(value["numerator_bits"],label+" numerator bits",0,max_bits)==abs(n).bit_length()
            and integer(value["denominator_bits"],label+" denominator bits",1,max_bits)==d.bit_length(),label+" false bit metadata")
    q=Fraction(n,d)
    try:preview=float(q)
    except OverflowError:preview=None
    if preview is not None and not math.isfinite(preview):preview=None
    if preview is None:require(value["float"] is None,label+" overflow preview policy changed")
    else:
        require(type(value["float"]) is float and math.isfinite(value["float"])
                and value["float"].hex()==preview.hex(),label+" finite preview differs from the exact ratio")
    return q


def rat(q):
    q=Fraction(q)
    try:preview=float(q)
    except OverflowError:preview=None
    if preview is not None and not math.isfinite(preview):preview=None
    return {"numerator_hex":hex(q.numerator),"denominator_hex":hex(q.denominator),
            "numerator_bits":abs(q.numerator).bit_length(),"denominator_bits":q.denominator.bit_length(),"float":preview}


def float_hex(text,label,*,uniform=False):
    require(type(text) is str and len(text)<=32,label+" must be bounded canonical float.hex")
    try:value=float.fromhex(text)
    except (ValueError,OverflowError) as error:raise ValueError(label+" invalid binary64 hex") from error
    require(math.isfinite(value) and value.hex()==text,label+" nonfinite/noncanonical binary64")
    if uniform:require(0<=value<1 and not(value==0 and math.copysign(1,value)<0),label+" must be a nonnegative uniform below one")
    return value


def parse_json(raw,label):
    require(type(raw) is bytes and len(raw)<=MAX_MEMBER_BYTES,label+" exceeds JSON byte cap")
    try:value=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_pairs,
        parse_constant=lambda _:(_ for _ in ()).throw(ValueError("Nonfinite JSON constant")))
    except (UnicodeError,ValueError,RecursionError) as error:raise ValueError(label+" is not bounded strict JSON") from error
    count=0
    def inspect(node,depth=0):
        nonlocal count
        count+=1;require(count<=1_000_000 and depth<=32,label+" exceeds JSON structure cap")
        if type(node) is dict:
            if RATIONAL_KEYS.intersection(node):rational(node,label)
            if {"raw_numerical_probability_zero","probability_zero","probability_clipping","independent_probability_zero","probability_error"}<=set(node):
                p=finite(node["raw_numerical_probability_zero"],label+" raw probability")
                require(-1e-12<=p<=1+1e-12,label+" raw probability exceeds roundoff guard")
                clipped=min(1.,max(0.,p));reference=finite(node["independent_probability_zero"],label+" reference probability")
                require(node["probability_zero"]==clipped and node["probability_clipping"]==abs(clipped-p)
                        and node["probability_error"]==abs(p-reference),label+" probability clipping/residual changed")
            for key,item in node.items():
                require(type(key) is str and len(key)<=300,label+" invalid key")
                if key in _FALSE_FLAGS:require(item is False,label+" escalates unsupported evidence claim: "+key)
                if key in {"native_synthesis_calls","native_qdk_queries","additional_dataset_trials","quantum_hardware_trials"}:
                    require(type(item) is int and item==0,label+" violates no-native/no-extra-trials scope")
                if (key.endswith("_error") or key.endswith("_clipping") or key.endswith("_infidelity")) and type(item) in (int,float):
                    require(finite(item,label)>=0,label+" negative/nonfinite residual")
                if key=="probability_zero":require(0<=finite(item,label)<=1,label+" applied probability out of range")
                inspect(item,depth+1)
        elif type(node) is list:
            for item in node:inspect(item,depth+1)
        elif type(node) is float:require(math.isfinite(node),label+" nonfinite number")
        elif type(node) is int:require(abs(node).bit_length()<=64,label+" unbounded JSON integer; use canonical hex")
        elif type(node) is str:require(len(node)<=MAX_MEMBER_BYTES,label+" text exceeds cap")
        else:require(node is None or type(node) is bool,label+" unsupported JSON type")
    inspect(value);return value


class Payload(dict):
    """Pinned physical bytes plus separately retained, bounded decoded JSON."""
    def __init__(self):
        super().__init__();self.decoded_json={};self.json_decoding_receipts={}


def decode_json_gzip(raw,label):
    require(type(raw) is bytes and 18<=len(raw)<=MAX_MEMBER_BYTES and raw[:10]==GZIP_HEADER,label+" invalid bounded scientific JSON gzip header")
    crc,expected=struct.unpack("<II",raw[-8:])
    require(expected<=MAX_MEMBER_BYTES,label+" decoded JSON exceeds member cap")
    stream=zlib.decompressobj(31)
    try:decoded=stream.decompress(raw,expected+1)
    except zlib.error as error:raise ValueError(label+" invalid scientific JSON gzip integrity") from error
    require(len(decoded)==expected and stream.eof and not stream.unconsumed_tail and not stream.unused_data
            and crc==zlib.crc32(decoded)&0xffffffff,label+" incomplete/overlong/concatenated scientific JSON gzip")
    return decoded


def read_json(payload,name,label=None):
    label=label or name
    require(name in payload,"Required JSON record missing: "+name)
    if name.endswith(".json.gz"):
        require(name in COMPRESSED_JSON_FILES,"Unreviewed compressed JSON role")
        if isinstance(payload,Payload) and name in payload.decoded_json:raw=payload.decoded_json[name]
        else:
            raw=decode_json_gzip(payload[name],name)
            if isinstance(payload,Payload):
                payload.decoded_json[name]=raw
                require(sum(len(v) for v in payload.decoded_json.values())<=len(COMPRESSED_JSON_FILES)*MAX_MEMBER_BYTES,"Aggregate decoded JSON cap exceeded")
                payload.json_decoding_receipts[name]={"decoded_bytes":len(raw),"decoded_sha256":hashlib.sha256(raw).hexdigest()}
        # Hash and parse the same bounded decoded bytes. The compressed SHA
        # is already independently admitted by the outer manifest and ZIP.
        hashlib.sha256(raw).digest()
    else:raw=payload[name]
    return parse_json(raw,label)


def compare_record(actual,expected,label,*,tolerance=2e-11):
    require(type(tolerance) in (int,float) and math.isfinite(tolerance) and 0<=tolerance<=2e-11,"Invalid comparison tolerance")
    if type(expected) is dict:
        keys(actual,expected,label)
        for key,value in expected.items():compare_record(actual[key],value,label+"."+key,tolerance=tolerance)
    elif type(expected) in (list,tuple):
        require(type(actual) is list and len(actual)==len(expected),label+" list shape changed")
        for i,(a,b) in enumerate(zip(actual,expected)):compare_record(a,b,label+f"[{i}]",tolerance=tolerance)
    elif isinstance(expected,float):
        # Trusted NumPy float64 reports are serialized by the producer as
        # ordinary JSON binary64 values; compare that representation.
        expected_float=float(expected)
        require(math.isfinite(expected_float) and abs(finite(actual,label)-expected_float)<=tolerance,label+" numerical value changed")
    elif type(expected) is bool:require(actual is expected,label+" Boolean claim changed")
    elif type(expected) is int:require(type(actual) is int and actual==expected,label+" integer changed")
    elif expected is None:require(actual is None,label+" must be null")
    else:require(type(actual) is type(expected) and actual==expected,label+" value changed")


def admit_bundle(bundle,manifest_sha256,archive_sha256,budget):
    require(is_sha(manifest_sha256) and is_sha(archive_sha256),"Both independent SHA-256 pins are mandatory")
    bundle=Path(bundle).absolute();require(".." not in bundle.parts,"Packet root has parent aliases")
    identities=_parents(bundle)
    manifest_raw=read_regular(bundle/"manifest.json",MAX_MEMBER_BYTES)
    archive_raw=read_regular(bundle/"download.zip",MAX_TOTAL_BYTES)
    require(hashlib.sha256(manifest_raw).hexdigest()==manifest_sha256,"Independent manifest SHA mismatch")
    require(hashlib.sha256(archive_raw).hexdigest()==archive_sha256,"Independent archive SHA mismatch")
    manifest=parse_json(manifest_raw,"manifest")
    keys(manifest,{"schema","files","source_frozen_before_after","native_synthesis_calls","native_qdk_queries","physical_estimation_executed","private_logs_included"},"manifest")
    require(manifest["schema"]=="openquantum.spectral_cdf.manifest.v1" and manifest["source_frozen_before_after"] is True
            and manifest["private_logs_included"] is False,"Manifest contract changed")
    files=manifest["files"];require(type(files) is dict and 1<=len(files)<=MAX_FILES-2,"Invalid manifest cardinality")
    total=0
    for name,row in files.items():
        _name(name);require(_allowed(name),"Unreviewed member "+name);keys(row,{"bytes","sha256"},"member identity")
        total+=integer(row["bytes"],"member bytes",0,MAX_MEMBER_BYTES);require(is_sha(row["sha256"]),"Invalid member SHA")
    require(total+len(manifest_raw)+len(archive_raw)<=MAX_TOTAL_BYTES,"Combined payload/manifest/archive cap exceeded")
    expected=set(files)|{"manifest.json","download.zip"}
    require(len({name.casefold() for name in expected})==len(expected),"Case-aliased member names")
    actual=set();directories=set();visits=0
    def walk(directory,relative=PurePosixPath()):
        nonlocal visits
        budget.check()
        with os.scandir(directory) as entries:
            for entry in entries:
                visits+=1;require(visits<=MAX_FILES*(MAX_DEPTH+1),"Directory traversal cap exceeded")
                name=(relative/entry.name).as_posix();_name(name);mode=entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(mode.st_mode):
                    identities[Path(entry.path)]=(mode.st_dev,mode.st_ino,mode.st_mode);directories.add(name)
                    walk(Path(entry.path),relative/entry.name)
                else:
                    require(stat.S_ISREG(mode.st_mode) and mode.st_nlink==1,"Linked/special packet member")
                    actual.add(name);require(len(actual)<=MAX_FILES,"Packet file cap exceeded")
    walk(bundle);require(actual==expected,"Packet is not closed membership")
    implied={p.as_posix() for name in expected for p in PurePosixPath(name).parents if p.as_posix()!="."}
    require(directories==implied,"Packet has unexplained directories")
    payload=Payload()
    for name,row in files.items():
        budget.check();raw=read_regular(bundle/name,MAX_MEMBER_BYTES)
        require(len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"],"Payload identity mismatch: "+name)
        payload[name]=raw
    payload["manifest.json"]=manifest_raw
    try:
        with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
            require(not archive.comment,"Decorated archive")
            infos=archive.infolist();require(len(infos)==len(payload),"Archive membership count changed")
            names=set();expanded=0
            for info in infos:
                budget.check();name=_name(info.filename)
                require(name not in names and name in payload and not info.is_dir(),"Duplicate/unexpected archive member")
                names.add(name)
                require(stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG) and not(info.flag_bits&1)
                        and not info.comment and not info.extra,"Linked/encrypted/decorated archive member")
                require(info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"Unsupported archive compression")
                expanded+=info.file_size
                require(info.file_size==len(payload[name]) and info.file_size<=MAX_MEMBER_BYTES and expanded<=MAX_TOTAL_BYTES,"Archive expansion cap exceeded")
                with archive.open(info) as handle:raw=handle.read(MAX_MEMBER_BYTES+1)
                require(raw==payload[name],"Archive bytes differ from admitted payload")
            require(names==set(payload),"Archive is not exact payload")
    except (zipfile.BadZipFile,RuntimeError,OSError,zlib.error) as error:raise ValueError("Invalid bounded archive") from error
    require(CODE_FILES<=set(payload),"Required 14-file source closure missing")
    require(is_sha(CORE_SHA256),"CDF science freeze pending; no captured import is authorized")
    for leaf,pin in (("spectral_cdf",CORE_SHA256),("qcels",ACCESS_SHA256),("phase_safe_qasm",PHASE_SHA256)):
        body=payload["code/src/openquantum/"+leaf+".py"]
        require(len(body)<=MAX_CODE_BYTES and hashlib.sha256(body).hexdigest()==pin,"Unreviewed executable "+leaf+" source")
    for name,raw in payload.items():
        if name.endswith((".json",".ipynb")):budget.check();parse_json(raw,name)
        elif name.endswith(".json.gz"):budget.check();read_json(payload,name)
    require({"study.json","kernel.json.gz","coefficients.json.gz","demo/source-classes.json.gz","host-timing.json","circuit-figure.json"}<=set(payload),"Required scientific records missing")
    study=read_json(payload,"study.json","study");validate_study(study,payload)
    _recheck_parents(identities)
    return bundle,payload,study


def validate_study(study,payload):
    keys(study,{"schema","model","profiles","kernel_file","coefficients_file","source_classes_file","scaling_file","scaling_rows","seed","no_simulation","source_snapshot","python_patch","compression_runtime","retention_preflight","versions","primary_methods_sources","source_module_execution_reported","whole_environment_attested","source_commit","source_commit_certificate","upstream_author_code_adopted","source_theorem_transferred","uniform_numeric_premises_proved","hardware_confidence_claimed","formalization_reproduced","physical_estimation_executed","native_synthesis_calls","native_qdk_queries"},"study")
    require(study["schema"]=="openquantum.spectral_cdf.study.v1" and study["kernel_file"]=="kernel.json.gz"
            and study["coefficients_file"]=="coefficients.json.gz" and study["source_classes_file"]=="demo/source-classes.json.gz","Study file contracts changed")
    require(type(study["no_simulation"]) is bool,"Simulation scope must be Boolean")
    integer(study["seed"],"reported seed",0,(1<<63)-1)
    compare_record(study["primary_methods_sources"],["PRX Quantum3,010318(2022); DOI10.1103/PRXQuantum.3.010318","arXiv2102.11340v2,submitted2022-02-03"],"primary method versions",tolerance=0)
    require(study["source_module_execution_reported"]=="captured entry bytes" and study["source_commit"] is None,"Historical provenance contract changed")
    require(study["python_patch"]=="3.12.14" and tuple(sys.version_info[:3])==(3,12,14),"Locked Python patch mismatch")
    compression=study["compression_runtime"]
    keys(compression,{"python_patch","zlib_build","zlib_runtime","applies_to_all_draw_blocks","whole_environment_attested"},"compression runtime report")
    require(compression["python_patch"]=="3.12.14" and compression["applies_to_all_draw_blocks"] is True
            and compression["whole_environment_attested"] is False,"Compression runtime report scope changed")
    for name in ("zlib_build","zlib_runtime"):
        require(type(compression[name]) is str and re.fullmatch(r"[A-Za-z0-9._+-]{1,64}",compression[name]),"Invalid reported compressor version")
    keys(study["versions"],LOCKED_VERSIONS,"versions")
    for name,version in LOCKED_VERSIONS.items():
        require(study["versions"][name]==version and importlib.metadata.version(name)==version,"Locked package metadata mismatch")
    keys(study["source_snapshot"],SOURCE_FILES,"source snapshot")
    for name,row in study["source_snapshot"].items():
        keys(row,{"bytes","sha256"},"source identity");body=payload["code/"+name]
        require(integer(row["bytes"],"source bytes",0,MAX_MEMBER_BYTES)==len(body) and is_sha(row["sha256"])
                and row["sha256"]==hashlib.sha256(body).hexdigest(),"Captured source identity join changed")
    try:ast.parse(payload["code/src/openquantum/__init__.py"].decode())
    except (UnicodeError,SyntaxError,RecursionError) as error:raise ValueError("Invalid bounded captured initializer") from error
    profiles=study["profiles"];require(type(profiles) is list and 1<=len(profiles)<=2,"Invalid profile inventory")
    names=[row.get("profile") if type(row) is dict else None for row in profiles]
    require(names==[name for name in PROFILES if name in names] and len(set(names))==len(names),"Incomplete/aliased profile ordering")
    for row in profiles:
        keys(row,{"profile","configuration","plan","result_file","resources_file","dataset_index_file","simulation_performed","status","energy_answer"},"study profile")
        require(row["simulation_performed"] is (not study["no_simulation"]),"Profile simulation scope differs")
        prefix=PREFIXES[row["profile"]]
        for key,suffix in (("result_file","results.json.gz"),("resources_file","resources.json"),("dataset_index_file","dataset-index.json")):
            expected=None if study["no_simulation"] else prefix+"/"+suffix
            require(row[key]==expected and (expected is None or expected in payload),"Profile file join changed")
        if study["no_simulation"]:require(row["status"]=="source_classes_only" and row["energy_answer"] is None,"Source-only profile claims an answer")
    require(study["scaling_rows"] in (0,6) and type(study["scaling_rows"]) is int
            and study["scaling_file"]==("scaling.json.gz" if study["scaling_rows"] else None),"Scaling inventory changed")
    expected_compressed={"kernel.json.gz","coefficients.json.gz","demo/source-classes.json.gz"}
    expected_compressed.update(row["result_file"] for row in profiles if row["simulation_performed"])
    if study["scaling_rows"]:
        expected_compressed.add("scaling.json.gz")
        expected_compressed.update(f"scaling/n{n}/source-classes.json.gz" for n in (1,2,4,8,16,32))
    require({name for name in payload if name.endswith(".json.gz")}==expected_compressed,"Compressed JSON role inventory/aliases changed")


@contextmanager
def captured_namespace(payload,identifier):
    require(is_sha(CORE_SHA256) and hashlib.sha256(payload.get("code/src/openquantum/spectral_cdf.py",b"")).hexdigest()==CORE_SHA256,"CDF science freeze pending or source unreviewed")
    prefix="_openquantum_cdf_saved_"+identifier[:16]
    require(not any(n==prefix or n.startswith(prefix+".") for n in sys.modules),"Replay namespace already exists")
    package=types.ModuleType(prefix);package.__path__=[];package.__package__=prefix;sys.modules[prefix]=package;names=[prefix]
    try:
        for leaf in ("phase_safe_qasm","qcels","spectral_cdf"):
            name=prefix+"."+leaf;filename="code/src/openquantum/"+leaf+".py"
            module=types.ModuleType(name);module.__package__=prefix;module.__file__=filename
            sys.modules[name]=module;names.append(name);setattr(package,leaf,module)
            exec(compile(payload[filename],filename,"exec"),module.__dict__)
        require(vars(package.spectral_cdf.DEFAULT_CAPS)==CAPS,"Accepted CDF caps changed")
        yield package.spectral_cdf
    finally:
        for name in reversed(names):sys.modules.pop(name,None)


def decode_draw_block(raw,row,label):
    keys(row,{"schema","file","encoding","struct","record_bytes","records","start_pair_index","raw_bytes","raw_sha256","shuffled_sha256","byte_shuffle_columns","byte_shuffle_order","source_prefix_hex_format","outcome_uniform_encoding","source_uniform_hex_format","gzip_header","all_source_columns_and_draw_fields_retained","forms_complete_batch"},label)
    require(row["schema"]=="openquantum.spectral_cdf.draw_block.v2" and row["encoding"]=="gzip-byte-shuffle-fixed-little-endian"
            and row["struct"]=="<hbbBHQQQQ" and type(row["record_bytes"]) is int and row["record_bytes"]==39,label+" codec changed")
    require(row["source_prefix_hex_format"]=="canonical_unsigned" and row["outcome_uniform_encoding"]=="exact_IEEE754_binary64_little_endian_bits"
            and row["source_uniform_hex_format"]=="python_float.hex" and row["gzip_header"]=="single_member_no_extra_name_comment_mtime0_level9_OS255"
            and row["all_source_columns_and_draw_fields_retained"] is True,label+" source encoding changed")
    require(type(row["byte_shuffle_columns"]) is int and row["byte_shuffle_columns"]==39
            and row["byte_shuffle_order"]=="column-major, inverse out[column::39]=in[column*rows:(column+1)*rows]"
            and is_sha(row["shuffled_sha256"]),label+" byte-shuffle transform changed")
    count=integer(row["records"],label+" rows",1,CAPS["batch_samples"])
    offset=integer(row["start_pair_index"],label+" offset",0,CAPS["total_pairs"])
    expected=39*count
    require(type(raw) is bytes and len(raw)<=MAX_MEMBER_BYTES and len(raw)>=18 and raw[:10]==GZIP_HEADER,label+" invalid bounded gzip header")
    require(type(row["raw_bytes"]) is int and row["raw_bytes"]==expected and is_sha(row["raw_sha256"]),label+" invalid raw identity")
    stream=zlib.decompressobj(31)
    try:body=stream.decompress(raw,expected+1)
    except zlib.error as error:raise ValueError(label+" invalid gzip integrity") from error
    require(len(body)==expected and stream.eof and not stream.unconsumed_tail and not stream.unused_data,label+" incomplete/overlong/concatenated gzip")
    crc,isize=struct.unpack("<II",raw[-8:])
    require(crc==zlib.crc32(body)&0xffffffff and isize==expected and hashlib.sha256(body).hexdigest()==row["shuffled_sha256"],label+" shuffled CRC/size/hash changed")
    restored=bytearray(expected)
    for column in range(39):restored[column::39]=body[column*count:(column+1)*count]
    require(hashlib.sha256(restored).hexdigest()==row["raw_sha256"],label+" original row-major raw hash changed")
    body=restored
    modes=[];X=[];Y=[];draws=[]
    for i,values in enumerate(DRAW_STRUCT.iter_unpack(body)):
        j,x,y,bits,comparisons,high,low,ux,uy=values
        require(-256<=j<=256 and x in (-1,1) and y in (-1,1) and 1<=bits<=128,label+" invalid row domain")
        prefix=(high<<64)|low;require(prefix.bit_length()<=bits,label+" unused prefix bits set")
        xu=struct.unpack("<d",struct.pack("<Q",ux))[0];yu=struct.unpack("<d",struct.pack("<Q",uy))[0]
        float_hex(xu.hex(),label+" X uniform",uniform=True);float_hex(yu.hex(),label+" Y uniform",uniform=True)
        modes.append(j);X.append(x);Y.append(y)
        draws.append({"pair_index":offset+i,"used_bits":bits,"prefix_hex":hex(prefix),"comparison_count":comparisons,
                      "X_uniform_hex":xu.hex(),"Y_uniform_hex":yu.hex()})
    return modes,X,Y,draws


def decode_dataset(payload,filename,profile,plan,budget,used):
    index=read_json(payload,filename,filename);used.add(filename)
    keys(index,{"schema","core_dataset_metadata","complete_pair_columns_stored","blocks","unencoded_final_draws","partial_last_batch_retained","incomplete_schedule_requires_inconclusive_replay","scientific_and_inference_replay_required"},"dataset index")
    require(index["schema"]=="openquantum.spectral_cdf.dataset_index.v2" and index["scientific_and_inference_replay_required"] is True,"Dataset index contract changed")
    meta=index["core_dataset_metadata"]
    keys(meta,{"status","profile","batch_samples","batches","requested_pairs","partial_trials","seed","rng","finite_rng_iid_formally_certified","sampler","outcomes","hardware_execution","sampler_bit_count","sampler_comparisons","sampler_redraws","abort","completed_pairs","zero_mode_pairs","sampler_abort_upper_ideal_uniform","completion_conditioned_law_claimed_iid"},"dataset metadata")
    require(meta["profile"]==profile and meta["status"] in ("complete","sampler_inconclusive"),"Unimplemented captured dataset case")
    for key,high in (("batch_samples",CAPS["batch_samples"]),("batches",CAPS["batches"]),("requested_pairs",CAPS["total_pairs"])):
        integer(meta[key],"dataset "+key,1,high)
    require(meta["batch_samples"]==plan["batch_samples"] and meta["batches"]==plan["batches"] and meta["requested_pairs"]==plan["data_pairs"],"Prescribed batch partition changed")
    require(meta["partial_trials"]==[] and meta["rng"]=="NumPy PCG64,three SeedSequence-spawned streams"
            and meta["sampler"]=="actual rational represented-coefficient norm,one dyadic prefix without redraw"
            and meta["outcomes"]=="classical seeded draws from provided checked ideal circuit laws", "Captured producer dataset convention changed")
    integer(meta["seed"],"reported dataset seed",0,(1<<63)-1)
    require(type(meta["sampler_redraws"]) is int and meta["sampler_redraws"]==0,"Capped redraw is forbidden")
    C=integer(meta["completed_pairs"],"completed pairs",0,plan["data_pairs"])
    require(type(index["complete_pair_columns_stored"]) is int and index["complete_pair_columns_stored"]==C,"Stored row count changed")
    Ns=plan["batch_samples"];blocks=index["blocks"]
    require(type(blocks) is list and len(blocks)==(C+Ns-1)//Ns,"Batch block coverage changed")
    modes=[];X=[];Y=[];draws=[]
    for i,row in enumerate(blocks):
        budget.check();count=min(Ns,C-i*Ns);name=PREFIXES[profile]+f"/data/batch-{i:04d}.bin.gz"
        require(row.get("file")==name and name in payload and row.get("start_pair_index")==i*Ns
                and row.get("records")==count and row.get("forms_complete_batch") is (count==Ns),"Canonical block path/offset/completion changed")
        a,b,c,d=decode_draw_block(payload[name],row,name);used.add(name)
        modes.extend(a);X.extend(b);Y.extend(c);draws.extend(d)
    final=index["unencoded_final_draws"];require(type(final) is list and len(final)<=1,"Invalid final unresolved draw inventory")
    if meta["status"]=="complete":require(C==plan["data_pairs"] and not final and meta["abort"] is None,"Incomplete data presented as complete")
    else:
        require(C<plan["data_pairs"] and len(final)==1 and final[0]==meta["abort"],"Aborted prefix was dropped or altered")
        keys(final[0],ABORT_DRAW_KEYS,"final sampler abort")
        require(type(final[0]["pair_index"]) is int and final[0]["pair_index"]==C
                and final[0]["status"]=="sampler_inconclusive","Final abort location/status changed")
        draws.append(final[0])
    require(index["partial_last_batch_retained"] is bool(C%Ns)
            and index["incomplete_schedule_requires_inconclusive_replay"] is (meta["status"]!="complete"),"Partial batch scope changed")
    dataset=dict(meta,modes=modes,X=X,Y=Y,draws=draws)
    return dataset


def replay_mode(prefix_text,used_bits,comparison_count,masses,cap,*,aborted=False,cumulative=None,total=None):
    integer(cap,"predeclared sampler cell bits",1,CAPS["cell_bits"])
    bits=integer(used_bits,"consumed prefix bits",1,cap)
    prefix=bigint(prefix_text,"sampler prefix",cap,nonnegative=True)
    require(prefix.bit_length()<=bits,"Sampler prefix exceeds consumed bits")
    if cumulative is None:
        total=sum(w for _,w in masses);ends=[];running=0
        for _,weight in masses:running+=weight;ends.append(running)
    else:ends=cumulative
    consumed=0;comparisons=0;selected=None
    while consumed<bits:
        consumed+=min(64,cap-consumed)
        require(consumed<=bits,"Consumed prefix is not a source-defined refinement stage")
        current=prefix>>(bits-consumed);scale=1<<consumed;left=current*total;right=(current+1)*total
        lo,hi=0,len(ends)
        while lo<hi:
            mid=(lo+hi)//2;comparisons+=1
            if left<ends[mid]*scale:hi=mid
            else:lo=mid+1
        comparisons+=1
        if lo<len(masses) and right<=ends[lo]*scale:
            require(consumed==bits and not aborted,"Earlier successful cell admission or false abort")
            selected=masses[lo][0];break
    require(type(comparison_count) is int and comparison_count==comparisons,"Sampler comparison count changed")
    if aborted:require(bits==cap and selected is None,"Abort did not exhaust the predeclared cap")
    else:require(selected is not None,"Complete draw has unresolved mass cell")
    return selected


def verify_dataset(dataset,plan,coefficients,probabilities,seed,budget,*,declared_probabilities=None):
    cap=integer(plan["sampler_cell_bits"],"sampler cell bits",1,CAPS["cell_bits"])
    require(cap==CAPS["cell_bits"],"Actual sampler/default cap mismatch")
    modes=dataset["modes"];M=plan["data_pairs"];C=len(modes)
    mass=coefficients.masses
    cumulative=[];running=0
    for _,weight in mass:running+=weight;cumulative.append(running)
    expected_abort=Fraction(M*(len(mass)-1),1<<cap)
    require(rational(plan["sampler_abort_upper_ideal_uniform"],"plan abort bound")==expected_abort
            and rational(dataset["sampler_abort_upper_ideal_uniform"],"dataset abort bound")==expected_abort,"Abort allowance not bound to actual cap")
    require(dataset["seed"]==seed,"Dataset/study reported seed join changed")
    total_bits=total_comparisons=0
    for i,draw in enumerate(dataset["draws"]):
        if i%4096==0:budget.check()
        aborted=i==C
        keys(draw,ABORT_DRAW_KEYS if aborted else DRAW_KEYS,"retained draw")
        require(type(draw["pair_index"]) is int and draw["pair_index"]==i,"Draw ordering changed")
        j=replay_mode(draw["prefix_hex"],draw["used_bits"],draw["comparison_count"],mass,cap,aborted=aborted,cumulative=cumulative,total=running)
        total_bits+=draw["used_bits"];total_comparisons+=draw["comparison_count"]
        if aborted:continue
        require(type(modes[i]) is int and modes[i]==j,"Selected signed mode differs from exact cell")
        for quad in ("X","Y"):
            uniform=float_hex(draw[quad+"_uniform_hex"],"retained "+quad+" uniform",uniform=True)
            p=probabilities[(j,quad)];outcome=dataset[quad][i]
            require(type(outcome) is int and outcome==(1 if uniform<p else -1),"Retained outcome/strict applied-probability comparator changed")
            if declared_probabilities is not None:
                declared=declared_probabilities[(j,quad)]
                require(outcome==(1 if uniform<declared else -1),"Stored applied probability conflicts with its retained outcome uniform")
    for name,value in (("sampler_bit_count",total_bits),("sampler_comparisons",total_comparisons),("zero_mode_pairs",sum(j==0 for j in modes))):
        require(type(dataset[name]) is int and dataset[name]==value,"Dataset counter changed: "+name)
    return {"completed_pairs":C,"attempted_draws":len(dataset["draws"]),"sampler_bits":total_bits,
            "sampler_comparisons":total_comparisons,"history_authenticated":False}


def model_record(record,module):
    require(type(record) is dict and {"n_data","z","x","bias","energy_center"}<=set(record),"Missing model fields")
    model=module.CDFModel(integer(record["n_data"],"data wires",1,32),
        z=finite(record["z"],"z"),x=finite(record["x"],"x"),bias=finite(record["bias"],"bias"),energy_center=finite(record["energy_center"],"energy center"))
    compare_record(record,model.record(),"model",tolerance=0)
    return model


def config_record(record,module):
    keys(record,{"delta","eta","epsilon_A","profile","empirical_requested_batch_samples","empirical_requested_batches","failure_target","source_adaptive_theorem_transferred"},"configuration")
    require(record["profile"] in PROFILES,"Unimplemented confidence profile")
    config=module.CDFConfig(delta=rational(record["delta"],"delta",64),eta=rational(record["eta"],"eta",64),
        epsilon_A=rational(record["epsilon_A"],"epsilon A",64),profile=record["profile"],
        batch_samples=integer(record["empirical_requested_batch_samples"],"empirical samples",1,CAPS["batch_samples"]),
        batches=integer(record["empirical_requested_batches"],"empirical batches",1,CAPS["batches"]),
        failure_target=rational(record["failure_target"],"failure target",64))
    compare_record(record,config.record(),"configuration",tolerance=0)
    return config


def exact_pi(bits):
    integer(bits,"pi bits",1,CAPS["pi_bits"])
    terms=1
    def enclosure(inverse,count):
        value=Fraction(0)
        for k in range(count):value+=Fraction((-1)**k,(2*k+1)*inverse**(2*k+1))
        other=value+Fraction((-1)**count,(2*count+1)*inverse**(2*count+1))
        return min(value,other),max(value,other)
    while terms<=CAPS["pi_terms"]:
        a,b=enclosure(5,terms);c,d=enclosure(239,terms)
        lower,upper=16*a-4*d,16*b-4*c
        require(max(lower.numerator.bit_length(),lower.denominator.bit_length(),upper.numerator.bit_length(),upper.denominator.bit_length())<=CAPS["integer_bits"],"Independent pi arithmetic exceeds bound")
        if upper-lower<=Fraction(1,1<<bits) and 3<lower<upper<Fraction(22,7):return lower,upper,(lower+upper)/2
        terms*=2
    raise ValueError("No bounded declared pi certificate")


def verify_filter(kernel,coefficients,config,budget):
    d=integer(kernel.get("degree"),"filter degree",1,CAPS["degree"])
    delta=rational(kernel["delta"],"kernel delta",64);epsilon=rational(kernel["epsilon_A"],"kernel epsilon",64)
    require(delta==config.delta and epsilon==config.epsilon_A,"Filter/config parameters differ")
    a=(delta/3)**2;A,B=a.numerator,a.denominator;h=2*B
    previous=[1];current=[A+B,2*A,A+B];first=None
    for degree in range(1,d+1):
        budget.check()
        require(all(abs(v).bit_length()<=CAPS["integer_bits"] for v in current),"Independent Laurent operand bound exceeded")
        require(sum(abs(v).bit_length() for v in current)<=CAPS["live_integer_bits"],"Independent live Laurent bound exceeded")
        power=h**degree
        if current[degree]>0 and epsilon*current[degree]>=2*power:
            first=degree;break
        if degree<d:
            updated=[0]*(len(current)+2)
            for i,v in enumerate(current):
                updated[i]+=2*(A+B)*v;updated[i+1]+=4*A*v;updated[i+2]+=2*(A+B)*v
            for i,v in enumerate(previous):updated[i+2]-=h*h*v
            previous,current=current,updated
    require(first==d,"Claimed degree is not the first finite admitted unsquared degree")
    require(rational(kernel["a"],"kernel a")==a and bigint(kernel["h_hex"],"kernel h",256,nonnegative=True)==h
            and bigint(kernel["power_h_hex"],"power h",nonnegative=True)==h**d,"Kernel scale changed")
    require(type(kernel["scaled_coefficients_hex"]) is list and len(kernel["scaled_coefficients_hex"])==2*d+1,"Laurent shape changed")
    require([bigint(v,"Laurent coefficient") for v in kernel["scaled_coefficients_hex"]]==current,"Signed unsquared recurrence differs")
    require(rational(kernel["q0"],"q0")==Fraction(current[d],h**d),"Actual normalization changed")
    pi=exact_pi(integer(coefficients["pi_enclosure_bits"],"pi bits",1,CAPS["pi_bits"]))
    for field,value in zip(("pi_lower","pi_upper","pi_hat"),pi):require(rational(coefficients[field],field)==value,"Exact Machin enclosure changed")
    D=1+3*epsilon/2;c0=(1+epsilon)/(2+3*epsilon)
    r={j:Fraction(current[j+d],current[d]*j)/D for j in range(-d,d+1) if j and j%2 and current[j+d]}
    keys(coefficients["odd_r"],{str(j) for j in r},"signed odd coefficients")
    for j,value in r.items():require(rational(coefficients["odd_r"][str(j)],"signed odd r")==value,"Signed odd Fourier coefficient changed")
    require(rational(coefficients["c0"],"c0")==c0 and rational(coefficients["affine_D"],"affine D")==D,"Affine Fourier adjustment changed")
    magnitudes={0:c0,**{j:abs(value)/pi[2] for j,value in r.items()}};norm=sum(magnitudes.values(),Fraction())
    require(rational(coefficients["norm"],"represented norm")==norm,"Sampler/estimator norm is not its own represented norm")
    S=sum(abs(value) for j,value in r.items() if j>0)
    require(rational(coefficients["coefficient_l1_bias_bound"],"coefficient bias")==2*S*(pi[1]-pi[0])/pi[0]**2,"Coefficient bias changed")
    rows=coefficients["masses"];require(type(rows) is list and len(rows)==len(magnitudes)<=257,"Active mass support changed")
    total=bigint(coefficients["total_mass_hex"],"total mass",CAPS["mass_bits"],nonnegative=True)
    require(total>0,"Positive represented total mass required")
    cumulative=[];running=0;divisor=0
    for row,j in zip(rows,sorted(magnitudes)):
        keys(row,{"mode","mass_hex"},"mass row")
        require(type(row["mode"]) is int and row["mode"]==j,"Signed sampler mode ordering changed")
        mass=bigint(row["mass_hex"],"mass",CAPS["mass_bits"],nonnegative=True)
        require(mass>0 and Fraction(mass,total)==magnitudes[j]/norm,"Actual coefficient-magnitude law changed")
        running+=mass;divisor=math.gcd(divisor,mass);cumulative.append(hex(running))
    require(running==total and divisor==1 and coefficients["cdf_ends_hex"]==cumulative,"Reduced shared cumulative masses changed")
    return {"degree":d,"active_modes":len(rows),"maximum_laurent_entries":len(current),"pi_certificate_replayed":True}


def point_record(point,delta):
    a,b=point
    return {"pi_coefficient":rat(a),"delta_coefficient":rat(b),"numeric_preview":float(a)*math.pi+float(b*delta)}


def point_enclosure(point,delta,lower=Fraction(3),upper=Fraction(22,7)):
    a,b=point;x=a*lower+b*delta;y=a*upper+b*delta
    return min(x,y),max(x,y)


def real_batch_report(coefficients,dataset,query,budget):
    Ns=dataset["batch_samples"];Nb=dataset["batches"];M=len(dataset["modes"])
    require(dataset["status"]=="complete" and not dataset["partial_trials"] and M==Ns*Nb,"Incomplete batches cannot enter inference")
    require(math.isfinite(query) and abs(query)<=2,"Invalid real CDF query")
    signs={j:1 if value>0 else -1 for j,value in coefficients.r};norm=float(coefficients.norm);means=[]
    for batch in range(Nb):
        budget.check();chunks=[]
        for begin in range(batch*Ns,(batch+1)*Ns,CAPS["evaluation_chunk"]):
            end=min(begin+CAPS["evaluation_chunk"],(batch+1)*Ns);values=[]
            for i in range(begin,end):
                j=dataset["modes"][i];x=dataset["X"][i];y=dataset["Y"][i]
                value=norm*x if j==0 else norm*signs[j]*(y*math.cos(j*query)+x*math.sin(j*query))
                require(math.isfinite(value),"Nonfinite signed real estimate");values.append(value)
            chunks.append(math.fsum(values))
        means.append(math.fsum(chunks)/Ns)
    nonzero=sum(j!=0 for j in dataset["modes"])
    return {"real_batch_means":means,"sample_terms":M,"phasor_sine_evaluations":nonzero,"phasor_cosine_evaluations":nonzero,
            "modulus_used":False,"estimates_clipped":False,"maximum_chunk_samples":min(Ns,CAPS["evaluation_chunk"]),"uniform_evaluation_error_proved":False}


def replay_partition_arithmetic(module,coefficients,config,steps,dataset):
    if config.profile==PROFILES[0]:required_Ns,required_Nb=config.batch_samples,config.batches
    else:
        count=512*coefficients.norm**2/config.eta**2
        required_Ns=-(-count.numerator//count.denominator)
        union=Fraction((1<<steps)-1)/(15*config.failure_target/16);k=0
        while 1<<k<union:k+=1
        required_Nb=8*k+1
    Ns,Nb,arithmetic=module._required_batches(coefficients,config,steps,module.DEFAULT_CAPS)
    require(type(Ns) is int and type(Nb) is int and (Ns,Nb)==(required_Ns,required_Nb)
            ==(dataset["batch_samples"],dataset["batches"]),"Independent prescribed partition/count mismatch")
    require(type(arithmetic) is dict,"Partition arithmetic ledger missing")
    return arithmetic


def fresh_recovery(coefficients,dataset,config,budget,*,partition_arithmetic=None):
    if dataset["status"]!="complete":return {"status":"incomplete_dataset","returned_energy":False,"queries":[]}
    value=Fraction(22,7)/config.delta-2;steps=0
    while 1<<steps<value:steps+=1
    require(steps<=CAPS["search_steps"] and steps*len(dataset["modes"])<=CAPS["query_terms"],"Prescribed query work exceeds caps")
    lower=(Fraction(-1,3),Fraction(0));upper=(Fraction(1,3),Fraction(0));queries=[];spent=0
    for step in range(steps+1):
        width=(upper[0]-lower[0],upper[1]-lower[1]);lo,hi=point_enclosure(width,config.delta)
        if lo<=2*config.delta<hi:lo,hi=point_enclosure(width,config.delta,coefficients.pi_lower,coefficients.pi_upper)
        if hi<=2*config.delta:
            midpoint=((lower[0]+upper[0])/2,(lower[1]+upper[1])/2)
            return {"status":"empirical_result" if config.profile==PROFILES[0] else "conditional_premises_pending",
                "phase_answer":point_record(midpoint,config.delta),"final_lower":point_record(lower,config.delta),"final_upper":point_record(upper,config.delta),
                "final_width_enclosure":[rat(lo),rat(hi)],"queries":queries,"evaluated_sample_terms":spent,
                "required_partition_arithmetic":partition_arithmetic,
                "source_adaptive_theorem_transferred":False,"hardware_or_formal_confidence":False,"guaranteed_return_certificate":False}
        if lo<=2*config.delta or step==steps:return {"status":"numerical_stop_inconclusive","queries":queries,"evaluated_sample_terms":spent,"returned_energy":False}
        query=((lower[0]+upper[0])/2,(lower[1]+upper[1])/2);before=[point_record(lower,config.delta),point_record(upper,config.delta)]
        numeric=point_record(query,config.delta)["numeric_preview"];report=real_batch_report(coefficients,dataset,numeric,budget)
        vote=real_majority(report["real_batch_means"],config.eta);decision=vote["decision"]
        if decision==0:upper=(query[0],query[1]+Fraction(2,3))
        else:lower=(query[0],query[1]-Fraction(2,3))
        spent+=report["sample_terms"]
        queries.append({"step":step,"query":point_record(query,config.delta),"before":before,
                        "after":[point_record(lower,config.delta),point_record(upper,config.delta)],"batch_estimates":report,"vote":vote})
    raise ValueError("Unreachable CDF recovery stop")


def real_majority(means,eta):
    require(type(means) is list and means and 0<eta<1,"Invalid real majority input")
    votes=[Fraction(finite(value,"real batch mean"))>3*eta/4 for value in means];high=sum(votes)
    return {"decision":0 if 2*high>len(votes) else 1,"high_votes":high,"batches":len(votes),
            "strict_high_votes":votes,"threshold":rat(3*eta/4),"majority_tie_to_one":True}


def validate_stored_votes(recovery,eta,batches):
    for query in recovery.get("queries",[]):
        means=query["batch_estimates"]["real_batch_means"]
        require(type(means) is list and len(means)==batches,"Stored real batch cardinality changed")
        compare_record(query["vote"],real_majority(means,eta),"stored real means/strict vote join",tolerance=0)


def source_trial(payload,model,j,quad,module,*,stem=None,used=None):
    protocol=module.build_trial(model,j,quad);protocol_record=module.literal_trial_record(protocol)
    lowered=module.qcels.lower_trial(protocol);expected=module.literal_trial_record(lowered)
    text=module.dumps_phase_safe(lowered,max_qubits=33,max_operations=MAX_OPERATIONS)
    actual,_=_literal(expected,module);require(literal_depth(expected)==lowered.depth(),"Independent dependency depth differs")
    if stem is not None:
        require(stem+".json" in payload and stem+".qasm" in payload,"Actual literal/QASM pair missing")
        record=read_json(payload,stem+".json","literal source")
        actual,_=_literal(record,module);compare_record(record,expected,"literal source",tolerance=0);_whole_phase(actual,lowered)
        require(hashlib.sha256(json.dumps(record,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
                ==hashlib.sha256(json.dumps(expected,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest(),"Canonical literal numeric encoding changed")
        require(module.dumps_phase_safe(actual,max_qubits=33,max_operations=MAX_OPERATIONS).encode()==payload[stem+".qasm"]==text.encode(),"Phase-preserving literal/QASM bytes changed")
        if used is not None:used.update((stem+".json",stem+".qasm"))
    return expected,protocol_record


def verify_sources(payload,filename,model,coefficients,module,budget,used,*,demo=False,witnesses=None):
    saved=read_json(payload,filename,filename);used.add(filename)
    expected=module.materialize_trial_classes(model,coefficients)
    compare_record(saved,expected,"actual source classes",tolerance=0)
    literals={};protocols={}
    for j in coefficients.modes:
        budget.check()
        for quad in ("X","Y"):
            stem=f"demo/circuits/mode-{j:+04d}-{quad}" if demo else None
            if witnesses and quad in witnesses and witnesses[quad]["mode"]==j:
                row=witnesses[quad];stem=row["literal"][:-5]
                require(row["qasm"]==stem+".qasm","Wide witness file pair changed")
            if demo or stem is not None:
                literal,protocol=source_trial(payload,model,j,quad,module,stem=stem,used=used)
                literals[(j,quad)]=literal;protocols[(j,quad)]=protocol
    return saved,literals,protocols


class SmallReference:
    """Independent applied onsite matrix and full scalar-phase operator."""
    def __init__(self,model):
        import numpy as np
        require(model.n_data<=4,"Independent dense width cap exceeded")
        self.model=model;size=1<<model.n_data;matrix=np.zeros((size,size),complex)
        applied=float(model.bias-model.energy_center)
        for word in range(size):
            matrix[word,word]=applied
            for wire in range(model.n_data):
                matrix[word,word]+=model.z*(1-2*((word>>wire)&1));matrix[word^(1<<wire),word]+=model.x
        self.energies,self.vectors=np.linalg.eigh(matrix);self.size=size
        self.h=np.array([[1,1],[1,-1]],complex)/math.sqrt(2)
        permutation=np.zeros((size,size),complex)
        for word in range(size):permutation[word^(size-1),word]=1
        self.preparation=np.kron(permutation,self.h);self.state=np.zeros(size,complex);self.state[-1]=1
    def trial(self,j,time,literals,protocols):
        import numpy as np
        size=self.size;even=np.arange(0,2*size,2);odd=even+1
        evolution=(self.vectors*np.exp(-1j*time*self.energies))@self.vectors.conj().T
        controlled=np.zeros((2*size,2*size),complex)
        controlled[np.ix_(even,even)]=np.eye(size);controlled[np.ix_(odd,odd)]=evolution
        signal=np.vdot(self.state,evolution@self.state);quads={};maximum=0.
        for quad in ("X","Y"):
            literal=literals[(j,quad)];protocol=protocols[(j,quad)]
            actual=literal_matrix(literal);unlowered=literal_matrix(protocol,protocol=True)
            read=np.kron(np.eye(size),self.h if quad=="X" else self.h@np.diag([1,-1j]))
            expected=read@controlled@self.preparation
            error=float(np.linalg.norm(actual-expected,2));maximum=max(maximum,error)
            state=unlowered[:,0];p=float(np.sum(abs(state[even])**2))
            desired=float(.5*(1+(signal.real if quad=="X" else signal.imag)))
            lowered_state=actual[:,0]
            quads[quad]={"probability_zero":min(1.,max(0.,p)),"independent_probability_zero":desired,
                         "full_error":error,"density_error":float(np.linalg.norm(np.outer(state,state.conj())-np.outer(lowered_state,lowered_state.conj()),2))}
            maximum=max(maximum,abs(p-desired),quads[quad]["density_error"])
        require(maximum<=1e-9,"Independent literal/source full-phase check failed")
        return quads,maximum


def checked_probabilities(model,coefficients,module,literals,protocols,budget):
    require(model.n_data<=4,"Inference claims exceed the separate dense simulation cap")
    checked=module.validate_ideal_classes(model,coefficients)
    reference=SmallReference(model);maximum=0.
    for j,report in zip(coefficients.modes,checked["checks"]):
        budget.check();independent,error=reference.trial(j,float(j*model.tau),literals,protocols);maximum=max(maximum,error)
        require(report["dirty_initial_resets_executed"] is True,"Dirty reset channel was not checked")
        for quad in ("X","Y"):
            p=checked["probabilities"][(j,quad)];require(0<=p<=1,"Fresh applied probability outside [0,1]")
            require(abs(p-independent[quad]["probability_zero"])<=1e-9,"Fresh applied circuit probability differs from independent word")
            require(abs(report["quadratures"][quad]["independent_probability_zero"]-independent[quad]["independent_probability_zero"])<=1e-9,"Independent probability differs")
    require(len(checked["checks"])==len(coefficients.modes),"Checked source cardinality changed")
    return checked["probabilities"],{k:v for k,v in checked.items() if k!="probabilities"},maximum


def resource_record(model,dataset,sources,module):
    rows=sources["classes"];lookup={(r["mode"],r["quadrature"]):r for r in rows}
    occurrences=Counter((j,q) for j in dataset["modes"] for q in ("X","Y"));counts=Counter();gates=depth=shots=0
    requested=applied=longest_requested=longest_applied=scalar=Fraction();used=[]
    for key,multiplicity in sorted(occurrences.items()):
        row=lookup[key]
        for name,value in row["primitive_counts"].items():counts[name]+=multiplicity*value
        gates+=multiplicity*row["primitive_operations"];depth+=multiplicity*row["dependency_depth"];shots+=multiplicity
        a=abs(rational(row["requested_time"],"resource requested time"));b=abs(Fraction(float_hex(row["applied_time_hex"],"resource applied time")))
        requested+=multiplicity*a;applied+=multiplicity*b;longest_requested=max(longest_requested,a);longest_applied=max(longest_applied,b)
        scalar=max(scalar,rational(row["scalar_phase_conversion_error"],"scalar conversion error"))
        used.append({"mode":key[0],"quadrature":key[1],"multiplicity":multiplicity,"qasm_sha256":row["qasm_sha256"],"primitive_operations_per_trial":row["primitive_operations"]})
    eligible=dataset["status"]=="complete" and len(dataset["modes"])==dataset["batch_samples"]*dataset["batches"] and not dataset["partial_trials"]
    require(counts["reset"]==shots*(model.n_data+1) and counts["measure"]==shots,"Fresh reset/readout accounting changed")
    result={"schema":"openquantum.spectral_cdf.resources.v1","completed_pairs":len(dataset["modes"]),"dataset_status":dataset["status"],"inference_eligible":eligible,
        "incomplete_final_trials":0,"counted_fresh_trial_occurrences":shots,"complete_preparations":shots,"initial_wire_resets":shots*(model.n_data+1),"flag_readouts":shots,
        "zero_mode_pairs":sum(j==0 for j in dataset["modes"]),"zero_mode_quantum_trials":2*sum(j==0 for j in dataset["modes"]),
        "logical_qubits":model.n_data+1 if shots else 0,"provisioned_trial_width":model.n_data+1,"primitive_counts_all_occurrences":dict(counts),
        "primitive_operations_all_occurrences":gates,"serial_dependency_depth_sum":depth,"source_space_times_serial_depth_proxy":(model.n_data+1)*depth,
        "requested_evolution_magnitude":rat(requested),"applied_evolution_magnitude":rat(applied),"requested_maximum_time":rat(longest_requested),"applied_maximum_time":rat(longest_applied),
        "requested_design_cutoff":sources["requested_design_cutoff"],"maximum_scalar_phase_conversion_error":rat(scalar),"source_multiplicities":used,
        "materialized_class_programs":len(rows),"materialized_class_primitives":sources["materialized_source_primitives"],"class_cache_discounts_quantum_work":False,
        "full_repeated_schedule_materialized":False,"consumed_prefix_within_materialization_cap":gates<=CAPS["schedule_primitives"],
        "full_repeated_schedule_within_materialization_cap":eligible and gates<=CAPS["schedule_primitives"],"full_repeated_qasm_emitted":False,
        "hardware_execution":False,"continuous_rotation_basis_only":True,"arbitrary_rotation_synthesis_executed":False,"physical_estimation_executed":False,
        "native_synthesis_calls":0,"native_qdk_queries":0,"physical_exclusions":["rotation synthesis","encoding/reset/readout faults and latency","protected classical sampler/controller/filter","factories,routing,idle exposure"]}
    compare_record(module.count_complete_schedule(model,dataset,sources),result,"independent occurrence ledger",tolerance=0)
    return result


def independent_reference(model):
    omega=math.hypot(model.z,model.x);g=.5*(1+model.z/omega)
    energies=[model.bias+(2*k-model.n_data)*omega for k in range(model.n_data+1)]
    weights=[math.comb(model.n_data,k)*g**(model.n_data-k)*(1-g)**k for k in range(model.n_data+1)]
    return {"energies":energies,"weights":weights,"ground_energy":energies[0],"ground_weight":weights[0],"binomial_degeneracies_grouped":True,"decoder_input":False}


def energy_record(model,coefficients,config,recovery,reference):
    point=recovery["phase_answer"]
    a=rational(point["pi_coefficient"],"answer pi coefficient",256);b=rational(point["delta_coefficient"],"answer delta coefficient",256)
    lo,hi=point_enclosure((a,b),config.delta,coefficients.pi_lower,coefficients.pi_upper)
    lo=Fraction(model.energy_center)+lo/model.tau;hi=Fraction(model.energy_center)+hi/model.tau
    answer=model.energy_center+point_record((a,b),config.delta)["numeric_preview"]/float(model.tau)
    radius=float(config.delta/model.tau)
    cdf=lambda x:math.fsum(p for e,p in zip(reference["energies"],reference["weights"]) if e<=x)
    return {"numeric":answer,"exact_point_enclosure":[rat(lo),rat(hi)],
        "numeric_preview_error_upper":rat(max(abs(Fraction(answer)-lo),abs(Fraction(answer)-hi))),
        "algorithmic_requested_radius":rat(config.delta/model.tau),"ground_reference_error":abs(answer-reference["ground_energy"]),
        "blurred_reference_conditions":{"upper_cdf":cdf(answer+radius),"lower_cdf":cdf(answer-radius)},
        "empirical_reference_comparison_after_decoding":True,"finite_localization_or_hardware_certificate":False}


def verify_result(payload,row,model,config,kernel,coefficients,plan,sources,probabilities,verification,module,budget,used,seed):
    filename=row["result_file"];captured=read_json(payload,filename,filename);used.add(filename)
    keys(captured,{"schema","core_result_without_dataset_and_sources","dataset_index_file","source_classes_file"},"captured result")
    require(captured["schema"]=="openquantum.spectral_cdf.captured_result.v1" and captured["dataset_index_file"]==row["dataset_index_file"]
            and captured["source_classes_file"]=="demo/source-classes.json.gz","Captured-result reference join changed")
    result=captured["core_result_without_dataset_and_sources"]
    base={"schema","status","model","configuration","runtime","kernel","coefficients","plan","recovery","resources","verification","independent_reference","reference_used_by_decoder","source_theorem_transferred","uniform_numeric_premises_proved","hardware_confidence_claimed","formalization_reproduced","physical_estimation_executed","native_synthesis_calls","native_qdk_queries"}
    require(type(result) is dict and set(result) in (base,base|{"energy_answer"}),"Captured core-result fields changed")
    require(result["schema"]=="openquantum.spectral_cdf.result.v1","Unknown core-result schema")
    for label,expected in (("model",model.record()),("configuration",config.record()),("kernel",kernel.record()),("coefficients",coefficients.record()),("plan",plan)):
        compare_record(result[label],expected,"result "+label,tolerance=0)
    runtime={"python_patch":"3.12.14","versions":{n:LOCKED_VERSIONS[n] for n in ("qiskit","numpy","scipy")},
             "access_sha256":ACCESS_SHA256,"phase_sha256":PHASE_SHA256,"whole_environment_attested":False}
    compare_record(result["runtime"],runtime,"result runtime",tolerance=0)
    compare_record(result["verification"],verification,"fresh bounded circuit checks")
    dataset=decode_dataset(payload,row["dataset_index_file"],config.profile,plan,budget,used)
    declared={(check["mode"],quad):check["quadratures"][quad]["probability_zero"]
              for check in result["verification"]["checks"] for quad in ("X","Y")}
    data_report=verify_dataset(dataset,plan,coefficients,probabilities,seed,budget,declared_probabilities=declared)
    resources=resource_record(model,dataset,sources,module)
    compare_record(result["resources"],resources,"result resources",tolerance=0)
    used.add(row["resources_file"]);compare_record(read_json(payload,row["resources_file"],"standalone resources"),resources,"standalone resources",tolerance=0)
    partition_arithmetic=(replay_partition_arithmetic(module,coefficients,config,plan["search_steps_bound"],dataset)
                          if dataset["status"]=="complete" else None)
    recovery=fresh_recovery(coefficients,dataset,config,budget,partition_arithmetic=partition_arithmetic)
    validate_stored_votes(result["recovery"],config.eta,plan["batches"])
    compare_record(result["recovery"],recovery,"independent real decoder")
    if dataset["status"]=="complete":compare_record(module.invert_blurred_cdf(coefficients,dataset,config),recovery,"captured-source decoder replay")
    require(result["status"]==recovery["status"]==row["status"],"Inference status join changed")
    reference=independent_reference(model)
    compare_record(result["independent_reference"],reference,"post-decoder reference")
    if "phase_answer" in recovery:
        require("energy_answer" in result,"Completed decoder answer missing")
        answer=energy_record(model,coefficients,config,recovery,reference)
        compare_record(result["energy_answer"],answer,"post-decoder energy answer")
        compare_record(row["energy_answer"],answer,"profile answer join")
    else:require("energy_answer" not in result and row["energy_answer"] is None,"Inconclusive inference claims a final energy")
    return dataset,resources,{"profile":config.profile,"status":recovery["status"],"dataset_status":dataset["status"],
        "recovery":recovery,"data_replay":data_report,"fresh_trial_occurrences":resources["counted_fresh_trial_occurrences"],
        "inference_complete":dataset["status"]=="complete" and "phase_answer" in recovery}


def verify_scaling(payload,study,model,coefficients,configs,datasets,module,budget,used):
    if not study["scaling_rows"]:
        require("scaling.json.gz" not in payload,"Unlisted scaling file");return []
    rows=read_json(payload,"scaling.json.gz","scaling");used.add("scaling.json.gz")
    require(type(rows) is list and len(rows)==6,"Scaling rows changed")
    reports=[]
    for row,width in zip(rows,(1,2,4,8,16,32)):
        keys(row,{"n_data","model","plans","profile_occurrence_resources","source_class_materialization_only","same_signed_modes_and_multiplicities","wider_inference_simulation_performed","fixed_accuracy_success_validated","physical_estimation_executed","full_repeated_schedule_materialized","source_classes_file","source_witness_files"},"scaling row")
        require(type(row["n_data"]) is int and row["n_data"]==width and row["source_class_materialization_only"] is True
                and row["same_signed_modes_and_multiplicities"] is bool(datasets),"Scaling materialization scope changed")
        current=module.CDFModel(width,z=model.z,x=model.x,bias=model.bias,energy_center=model.energy_center)
        compare_record(row["model"],current.record(),"scaling model",tolerance=0)
        compare_record(row["plans"],[module.plan_workload(current,coefficients,c) for c in configs],"scaling plans",tolerance=0)
        filename=f"scaling/n{width}/source-classes.json.gz";require(row["source_classes_file"]==filename and filename in payload,"Scaling source file join changed")
        witness=row["source_witness_files"];keys(witness,() if width==1 else ("X","Y"),"source witnesses")
        if width!=1:
            selected=next(j for j in coefficients.modes if j<0)
            for quad in ("X","Y"):
                compare_record(witness[quad],{"mode":selected,"qasm":f"scaling/n{width}/source-only-{quad}.qasm","literal":f"scaling/n{width}/source-only-{quad}.json"},"wide source witness",tolerance=0)
        sources,_,_=verify_sources(payload,filename,current,coefficients,module,budget,used,witnesses=witness)
        keys(row["profile_occurrence_resources"],datasets,"scaling profile resources")
        for name,dataset in datasets.items():
            compare_record(row["profile_occurrence_resources"][name],resource_record(current,dataset,sources,module),"scaling repeated occurrences",tolerance=0)
        reports.append({"n_data":width,"source_programs":sources["source_programs"],"wider_inference_simulation_performed":False})
    return reports


def verify_figures_host(payload,study,model,coefficients,datasets,resources,used):
    main=next((datasets[name] for name in PROFILES if name in datasets),None)
    selected=next((j for j in (main["modes"] if main else ()) if j<0),next(j for j in coefficients.modes if j<0))
    figure=read_json(payload,"circuit-figure.json","circuit figure");used.add("circuit-figure.json")
    compare_record(figure,{"schema":"openquantum.spectral_cdf.circuit_figure.v1","figure_file":"circuit.svg","mode":selected,"quadrature":"Y",
        "requested_time":rat(selected*model.tau),"applied_time_hex":float(selected*model.tau).hex(),
        "sampled_member":main is not None and selected in main["modes"],
        "source_files":{"qasm":f"demo/circuits/mode-{selected:+04d}-Y.qasm","literal":f"demo/circuits/mode-{selected:+04d}-Y.json"},
        "additional_dataset_trials":0,"purpose":"visualization_of_retained_source_class"},"circuit figure joins",tolerance=0)
    host=read_json(payload,"host-timing.json","host timing");used.add("host-timing.json")
    keys(host,{"generation_stage_seconds","clock_excludes_interpreter_argument_and_source_admission","figure_work","hardware_runtime_measured","whole_invocation_timing_claimed"},"host timing")
    require(finite(host["generation_stage_seconds"],"reported generation duration")>=0
            and host["clock_excludes_interpreter_argument_and_source_admission"] is True,"Host clock scope changed")
    eligible=main is not None and main["status"]=="complete" and resources[main["profile"]]["inference_eligible"]
    count=len(main["modes"]) if eligible else 0
    grid=min(241,CAPS["query_terms"]//max(1,count)) if eligible else 0
    nonzero=sum(j!=0 for j in main["modes"]) if eligible else 0
    work={"grid_points":grid,"real_sample_terms":grid*count,"sines":grid*nonzero,"cosines":grid*nonzero,
          "reference_fourier_terms":grid*(model.n_data+1)*len(coefficients.modes),"reference_spectral_terms":grid*(model.n_data+1),"excluded_from_algorithmic_recovery_ledger":True}
    compare_record(host["figure_work"],work,"figure-work ledger",tolerance=0)
    require(("cdf.svg" in payload)==eligible,"Incomplete CDF visualization scope changed")
    for name in ("circuit.svg","modes.svg")+(("cdf.svg",) if eligible else ()):
        require(name in payload and b"<svg" in payload[name],"Retained SVG missing");used.add(name)
    return work


def verify_retention(study,plans,coefficients,payload):
    preflight=study["retention_preflight"]
    pairs=sum(p["data_pairs"] for p in plans)
    blocks=sum(p["batches"] for p in plans)
    largest=39*max(p["batch_samples"] for p in plans)
    expected={"source_snapshot_bytes":sum(len(payload["code/"+name]) for name in SOURCE_FILES),
        "complete_profile_pairs":pairs,"complete_draw_raw_bytes":39*pairs,"largest_uncompressed_draw_block_bytes":largest,
        "maximum_draw_blocks":blocks,"conservative_packet_files":4*len(coefficients.modes)+blocks+14+128,
        "final_compressed_envelope_cap_still_required":True,"preflight_certifies_final_compressed_size":False,"packet_cap_is_peak_RAM_claim":False}
    compare_record(preflight,expected,"retention preflight",tolerance=0)
    require(pairs<=CAPS["total_pairs"] and largest<=MAX_MEMBER_BYTES and expected["conservative_packet_files"]<=MAX_FILES,"Prescribed retention requirements exceed caps")


def verify_bundle(bundle,manifest_sha256,archive_sha256,*,max_seconds=60):
    budget=Budget(max_seconds)
    _,payload,study=admit_bundle(bundle,manifest_sha256,archive_sha256,budget)
    used=set(CODE_FILES)|{"manifest.json","study.json","kernel.json.gz","coefficients.json.gz","demo/source-classes.json.gz","README.md","summary.md"}
    with captured_namespace(payload,manifest_sha256) as module:
        model=model_record(study["model"],module);configs=[config_record(row["configuration"],module) for row in study["profiles"]]
        require(all(c.delta==configs[0].delta and c.epsilon_A==configs[0].epsilon_A for c in configs),"Common filter configurations differ")
        kernel=module.choose_filter_degree(configs[0]);coefficients=module.represent_coefficients(kernel)
        saved_kernel=read_json(payload,"kernel.json.gz","kernel");saved_coefficients=read_json(payload,"coefficients.json.gz","coefficients")
        filter_report=verify_filter(saved_kernel,saved_coefficients,configs[0],budget)
        compare_record(saved_kernel,kernel.record(),"current exact kernel",tolerance=0)
        compare_record(saved_coefficients,coefficients.record(),"current represented coefficients",tolerance=0)
        plans=[module.plan_workload(model,coefficients,config) for config in configs]
        require(sum(p["data_pairs"] for p in plans)<=CAPS["total_pairs"],"Combined profile workload exceeds cap")
        for row,plan in zip(study["profiles"],plans):compare_record(row["plan"],plan,"prescribed profile plan",tolerance=0)
        verify_retention(study,plans,coefficients,payload)
        sources,literals,protocols=verify_sources(payload,"demo/source-classes.json.gz",model,coefficients,module,budget,used,demo=True)
        datasets={};resources={};profiles=[];maximum=0.
        if not study["no_simulation"]:
            probabilities,verification,maximum=checked_probabilities(model,coefficients,module,literals,protocols,budget)
            for row,config,plan in zip(study["profiles"],configs,plans):
                dataset,resource,report=verify_result(payload,row,model,config,kernel,coefficients,plan,sources,probabilities,verification,module,budget,used,study["seed"])
                datasets[config.profile]=dataset;resources[config.profile]=resource;profiles.append(report)
        scaling=verify_scaling(payload,study,model,coefficients,configs,datasets,module,budget,used)
        figure_work=verify_figures_host(payload,study,model,coefficients,datasets,resources,used)
    require(used==set(payload),"Unexplained declared packet member")
    budget.check();complete=bool(profiles) and all(p["inference_complete"] for p in profiles)
    return {"schema":"openquantum.spectral_cdf.saved_replay.v1","status":"source-saved-ready" if not profiles or complete else "source-saved-inconclusive",
        "manifest_sha256":manifest_sha256,"archive_sha256":archive_sha256,"source_materialization_replayed":True,
        "saved_data_replayed":bool(profiles),"saved_inference_replayed":bool(profiles),"all_profiles_completed_inference":complete,
        "profiles":profiles,"filter_replay":filter_report,"scaling":scaling,"figure_work":figure_work,
        "maximum_small_source_error":maximum,"sampling_law_authenticated":False,"seed_reauthenticated":False,"outcome_history_authenticated":False,
        "decoded_scientific_json":payload.json_decoding_receipts,
        "uniform_numeric_premises_proved":False,"hardware_confidence_claimed":False,"formalization_reproduced":False,
        "physical_estimation_executed":False,"native_synthesis_calls":0,"native_qdk_queries":0,"qasm_importer_roundtrip":False,
        "publication_ready":False,"local_elapsed_guard_seconds":max_seconds,"process_supervision_authenticated":False}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle",type=Path);parser.add_argument("--manifest-sha256",required=True)
    parser.add_argument("--archive-sha256",required=True);parser.add_argument("--max-seconds",type=float,default=60)
    args=parser.parse_args(argv)
    print(json.dumps(verify_bundle(args.bundle,args.manifest_sha256,args.archive_sha256,max_seconds=args.max_seconds),sort_keys=True,allow_nan=False))


if __name__=="__main__":main()
