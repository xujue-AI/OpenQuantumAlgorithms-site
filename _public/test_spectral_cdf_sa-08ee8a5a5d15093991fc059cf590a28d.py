"""CDF saved-intake, exact law, real inference and packet mutation guards.

Synthetic codec/component checks establish their bounded local scope only.
Packet-dependent tests require genuine producer artifacts and accepted science
pins; missing packets never become passing algorithm evidence. The staged
suite is not run until the coordinator accepts the final CDF core source.
"""
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace
import copy
import gzip
import hashlib
import importlib.util
import json
import math
import os
import shutil
import struct
import sys
import zipfile
import zlib

import pytest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/verify_spectral_cdf_saved.py"


def load():
    spec=importlib.util.spec_from_file_location("cdf_saved_reader_under_test",SCRIPT)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def discover_packet():
    supplied=os.environ.get("OPENQUANTUM_CDF_TEST_PACKET")
    candidate=Path(supplied) if supplied else ROOT/"assets/generated/spectral-cdf"
    if not (candidate/"manifest.json").is_file() or not (candidate/"download.zip").is_file():
        raise RuntimeError("A genuine CDF test packet is required; supply OPENQUANTUM_CDF_TEST_PACKET. Missing evidence is not a pass.")
    return candidate


def pins(packet):return sha(packet/"manifest.json"),sha(packet/"download.zip")


def deterministic_gzip(raw):
    encoded=bytearray(gzip.compress(raw,compresslevel=9,mtime=0));encoded[9]=255
    return bytes(encoded)


def read_json(path):
    raw=path.read_bytes()
    if path.name.endswith(".json.gz"):
        stream=zlib.decompressobj(31);raw=stream.decompress(raw,4*1024*1024+1)
        assert len(raw)<=4*1024*1024 and stream.eof and not stream.unused_data and not stream.unconsumed_tail
    return json.loads(raw.decode())


def write_json(path,value):
    raw=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path.write_bytes(deterministic_gzip(raw) if path.name.endswith(".json.gz") else raw)


def refresh(packet):
    manifest=read_json(packet/"manifest.json")
    for name in list(manifest["files"]):
        path=packet/name
        if path.is_file():manifest["files"][name]={"bytes":path.stat().st_size,"sha256":sha(path)}
        else:del manifest["files"][name]
    write_json(packet/"manifest.json",manifest);(packet/"download.zip").unlink()
    with zipfile.ZipFile(packet/"download.zip","x",compression=zipfile.ZIP_DEFLATED) as archive:
        for name in [*manifest["files"],"manifest.json"]:
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o644<<16;archive.writestr(info,(packet/name).read_bytes())


@pytest.fixture(scope="module")
def module():return load()


@pytest.fixture(scope="module")
def packet():return discover_packet()


@pytest.fixture(scope="module")
def replay(module,packet):return module.verify_bundle(packet,*pins(packet))


@pytest.fixture
def copied(packet,tmp_path):
    target=tmp_path/"packet";shutil.copytree(packet,target)
    study=read_json(target/"study.json")
    if (target/"scaling").exists():shutil.rmtree(target/"scaling")
    if (target/"scaling.json.gz").exists():(target/"scaling.json.gz").unlink()
    study["scaling_rows"]=0;study["scaling_file"]=None
    if len(study["profiles"])==2:
        study["profiles"]=study["profiles"][:1]
        if (target/"conditional").exists():shutil.rmtree(target/"conditional")
    plans=[row["plan"] for row in study["profiles"]]
    preflight=study["retention_preflight"]
    preflight["complete_profile_pairs"]=sum(p["data_pairs"] for p in plans)
    preflight["complete_draw_raw_bytes"]=39*preflight["complete_profile_pairs"]
    preflight["largest_uncompressed_draw_block_bytes"]=39*max(p["batch_samples"] for p in plans)
    preflight["maximum_draw_blocks"]=sum(p["batches"] for p in plans)
    support=len(read_json(target/"coefficients.json.gz")["masses"])
    preflight["conservative_packet_files"]=4*support+preflight["maximum_draw_blocks"]+14+128
    write_json(target/"study.json",study);refresh(target)
    return target


def result_file(packet):
    study=read_json(packet/"study.json");row=study["profiles"][0]
    if not row["simulation_performed"]:pytest.skip("This mutation needs inference; the supplied real packet explicitly captures sources only.")
    path=packet/row["result_file"]
    return path,read_json(path),row


def block_fixture(module,values=None):
    values=values or (0,1,1,64,3,0,0,0,0)
    raw=struct.pack("<hbbBHQQQQ",*values)
    encoded=bytearray(gzip.compress(raw,compresslevel=9,mtime=0));encoded[9]=255
    row={"schema":"openquantum.spectral_cdf.draw_block.v2","file":"original/data/batch-0000.bin.gz",
        "encoding":"gzip-byte-shuffle-fixed-little-endian","struct":"<hbbBHQQQQ","record_bytes":39,"records":1,"start_pair_index":0,
        "raw_bytes":39,"raw_sha256":hashlib.sha256(raw).hexdigest(),"source_prefix_hex_format":"canonical_unsigned",
        "shuffled_sha256":hashlib.sha256(raw).hexdigest(),"byte_shuffle_columns":39,
        "byte_shuffle_order":"column-major, inverse out[column::39]=in[column*rows:(column+1)*rows]",
        "outcome_uniform_encoding":"exact_IEEE754_binary64_little_endian_bits","source_uniform_hex_format":"python_float.hex",
        "gzip_header":"single_member_no_extra_name_comment_mtime0_level9_OS255","all_source_columns_and_draw_fields_retained":True,
        "forms_complete_batch":True}
    return bytes(encoded),row


def test_reader_load_has_no_science_and_no_decimal_override(module):
    assert "spectral_cdf" not in vars(module)
    assert "sys.set_int_max_str_digits" not in SCRIPT.read_text()
    assert module.DRAW_STRUCT.size==39


def test_exact_rational_preview_and_underflow(module):
    for q in (Fraction(0),Fraction(-3,7),Fraction(1<<2000),Fraction(-1,1<<2000)):
        assert module.rational(module.rat(q),"fraction")==q
    record=module.rat(Fraction(-1,1<<2000));record["float"]=0.0
    with pytest.raises(ValueError):module.rational(record,"signed underflow")


@pytest.mark.parametrize("change",[
    ("numerator_hex","0X1"),("numerator_hex","0x01"),("numerator_hex","+0x1"),
    ("numerator_hex","-0x0"),("denominator_hex","-0x1"),("denominator_hex","0x0"),
    ("numerator_bits",True),("numerator_bits",0),("denominator_bits",2),
    ("float",None),("float",1),("float",float("nan")),("float",float("inf"))])
def test_five_key_fraction_rejects_aliases_and_false_metadata(module,change):
    record=module.rat(Fraction(1));record[change[0]]=change[1]
    with pytest.raises(ValueError):module.rational(record,"bad fraction")


def test_fraction_keys_reduction_and_text_preflight(module):
    record=module.rat(Fraction(1));record["extra"]=0
    with pytest.raises(ValueError):module.rational(record,"extra")
    record=module.rat(Fraction(1));del record["float"]
    with pytest.raises(ValueError):module.rational(record,"missing")
    record=module.rat(Fraction(1));record.update(numerator_hex="0x2",denominator_hex="0x2",numerator_bits=2,denominator_bits=2)
    with pytest.raises(ValueError):module.rational(record,"nonreduced")
    with pytest.raises(ValueError):module.bigint("0x"+"f"*8193,"oversize")


@pytest.mark.parametrize("raw",[b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":Infinity}',b'\xff',b'{"hardware_execution":true}',b'{"native_synthesis_calls":true}'])
def test_strict_json_and_no_claim_escalation(module,raw):
    with pytest.raises(ValueError):module.parse_json(raw,"bad JSON")


@pytest.mark.parametrize("tolerance",[True,-1,float("nan"),float("inf"),1e-3])
def test_comparison_tolerance_is_bounded(module,tolerance):
    with pytest.raises(ValueError):module.compare_record(0.,1.,"numeric",tolerance=tolerance)


def test_json_float_subclass_expected_comparison(module):
    import numpy as np
    module.compare_record({"residual":.125},{"residual":np.float64(.125)},"JSON-serialized report",tolerance=0)
    with pytest.raises(ValueError):module.compare_record(.126,np.float64(.125),"changed report")
    with pytest.raises(ValueError):module.compare_record(True,np.float64(1.),"Boolean alias")
    with pytest.raises(ValueError):module.compare_record(0.,np.float64(float("nan")),"nonfinite expected report")


def test_real_scores_remain_signed_and_above_one(module):
    coefficients=SimpleNamespace(norm=Fraction(2),r=((1,Fraction(1)),))
    dataset={"status":"complete","partial_trials":[],"batch_samples":1,"batches":1,"modes":[1],"X":[-1],"Y":[-1]}
    report=module.real_batch_report(coefficients,dataset,0.,module.Budget(60))
    assert report["real_batch_means"]==[-2.]
    dataset.update(modes=[0],X=[1],Y=[-1])
    assert module.real_batch_report(coefficients,dataset,0.,module.Budget(60))["real_batch_means"]==[2.]
    dataset["status"]="sampler_inconclusive"
    with pytest.raises(ValueError):module.real_batch_report(coefficients,dataset,0.,module.Budget(60))


def test_strict_real_vote_and_majority_tie(module):
    assert module.real_majority([.375],Fraction(1,2))["decision"]==1
    assert module.real_majority([1.,-1.],Fraction(1,2))["decision"]==1
    assert module.real_majority([1.,1.,-1.],Fraction(1,2))["decision"]==0


def test_partition_ledger_cannot_change_independent_prescribed_counts(module):
    coefficients=SimpleNamespace(norm=Fraction(2))
    config=SimpleNamespace(profile="full_tree_conditional",eta=Fraction(1,2),failure_target=Fraction(1,10))
    dataset={"batch_samples":8192,"batches":73}
    source=SimpleNamespace(DEFAULT_CAPS=None,_required_batches=lambda *args:(8191,73,{}))
    with pytest.raises(ValueError):module.replay_partition_arithmetic(source,coefficients,config,5,dataset)


def test_stored_vote_cannot_cross_threshold_inside_numeric_tolerance(module):
    vote=module.real_majority([.375+1e-12],Fraction(1,2))
    record={"queries":[{"batch_estimates":{"real_batch_means":[.375-1e-12]},"vote":vote}]}
    with pytest.raises(ValueError):module.validate_stored_votes(record,Fraction(1,2),1)


def test_declared_probability_cannot_cross_retained_uniform(module):
    coefficients=SimpleNamespace(masses=((0,1),))
    dataset={"modes":[0],"X":[1],"Y":[-1],"seed":17,"sampler_abort_upper_ideal_uniform":module.rat(0),
        "draws":[{"pair_index":0,"used_bits":64,"prefix_hex":"0x0","comparison_count":2,
                  "X_uniform_hex":.5.hex(),"Y_uniform_hex":.5.hex()}],
        "sampler_bit_count":64,"sampler_comparisons":2,"zero_mode_pairs":1}
    plan={"sampler_cell_bits":128,"data_pairs":1,"sampler_abort_upper_ideal_uniform":module.rat(0)}
    fresh={(0,"X"):.5+1e-12,(0,"Y"):.5};declared={(0,"X"):.5-1e-12,(0,"Y"):.5}
    with pytest.raises(ValueError,match="Stored applied probability"):
        module.verify_dataset(dataset,plan,coefficients,fresh,17,module.Budget(60),declared_probabilities=declared)


@pytest.mark.parametrize("kind",["missing","repeated","late"])
def test_dirty_source_reset_guard(module,kind):
    op=lambda name,q,c=[]:{"name":name,"parameters":[],"qubits":[q],"clbits":c}
    operations=[op("reset",0),op("reset",1),op("h",0),op("x",1),op("measure",0,[0])]
    if kind=="missing":del operations[1]
    elif kind=="repeated":operations.insert(1,op("reset",0))
    else:operations=[operations[0],operations[2],operations[3],operations[1],operations[4]]
    with pytest.raises(ValueError):module._literal({"qubits":2,"clbits":1,"global_phase":0.,"operations":operations},None)


def test_whole_scalar_phase_is_not_fitted_away(module):
    with pytest.raises(ValueError):module._whole_phase(SimpleNamespace(global_phase=math.pi),SimpleNamespace(global_phase=0.))
    module._whole_phase(SimpleNamespace(global_phase=2*math.pi),SimpleNamespace(global_phase=0.))


def test_exact_cell_boundary_and_same_prefix_refinement(module):
    masses=((-1,1),(1,1));scale=1<<64
    assert module.replay_mode(hex(scale//2-1),64,3,masses,128)==-1
    assert module.replay_mode(hex(scale//2),64,3,masses,128)==1
    with pytest.raises(ValueError):module.replay_mode("0x0",128,3,masses,128)
    with pytest.raises(ValueError):module.replay_mode("0x0",64,True,masses,128)


def test_ambiguous_cell_aborts_at_predeclared_cap_without_redraw(module):
    masses=((-1,1),(0,1),(1,1));prefix=(1<<64)//3
    assert module.replay_mode(hex(prefix),64,3,masses,64,aborted=True) is None
    with pytest.raises(ValueError):module.replay_mode(hex(prefix),64,3,masses,128,aborted=True)
    with pytest.raises(ValueError):module.replay_mode(hex(prefix),64,3,masses,64)


def test_lossless_block_decodes_exact_uniform_bits_and_prefix(module):
    xu=struct.unpack("<Q",struct.pack("<d",.5))[0]
    raw,row=block_fixture(module,(0,1,-1,64,3,0,7,xu,0))
    modes,X,Y,draws=module.decode_draw_block(raw,row,"block")
    assert (modes,X,Y)==([0],[1],[-1])
    assert draws==[{"pair_index":0,"used_bits":64,"prefix_hex":"0x7","comparison_count":3,"X_uniform_hex":.5.hex(),"Y_uniform_hex":0.0.hex()}]


def test_byte_column_shuffle_restores_multiple_rows_exactly(module):
    first=(0,1,-1,64,3,0,7,0,0);second=(-1,-1,1,128,6,1,9,0,0)
    original=struct.pack("<hbbBHQQQQ",*first)+struct.pack("<hbbBHQQQQ",*second)
    shuffled=b"".join(original[column::39] for column in range(39))
    _,row=block_fixture(module)
    row.update(records=2,raw_bytes=78,raw_sha256=hashlib.sha256(original).hexdigest(),shuffled_sha256=hashlib.sha256(shuffled).hexdigest())
    modes,X,Y,draws=module.decode_draw_block(deterministic_gzip(shuffled),row,"two rows")
    assert modes==[0,-1] and X==[1,-1] and Y==[-1,1]
    assert draws[0]["prefix_hex"]=="0x7" and draws[1]["prefix_hex"]==hex((1<<64)|9)
    assert [draw["pair_index"] for draw in draws]==[0,1]


@pytest.mark.parametrize("kind",["crc","truncated","trailing","concatenated","header","raw_hash","shuffled_hash","shuffle_columns","shuffle_order","raw_size","extra_key","overlong"])
def test_bounded_single_gzip_integrity(module,kind):
    raw,row=block_fixture(module)
    if kind=="crc":raw=raw[:-8]+bytes([raw[-8]^1])+raw[-7:]
    elif kind=="truncated":raw=raw[:-1]
    elif kind=="trailing":raw+=b"x"
    elif kind=="concatenated":raw+=raw
    elif kind=="header":raw=raw[:9]+b"\x03"+raw[10:]
    elif kind=="raw_hash":row["raw_sha256"]="0"*64
    elif kind=="shuffled_hash":row["shuffled_sha256"]="0"*64
    elif kind=="shuffle_columns":row["byte_shuffle_columns"]=True
    elif kind=="shuffle_order":row["byte_shuffle_order"]="row-major"
    elif kind=="raw_size":row["raw_bytes"]=40
    elif kind=="extra_key":row["extra"]=True
    else:
        encoded=bytearray(gzip.compress(b"\0"*10000,compresslevel=9,mtime=0));encoded[9]=255;raw=bytes(encoded)
    with pytest.raises(ValueError):module.decode_draw_block(raw,row,"bad block")


def test_compressed_scientific_json_admission_and_receipt(module):
    payload=module.Payload();payload["kernel.json.gz"]=deterministic_gzip(b'{"x":1}\n')
    assert module.read_json(payload,"kernel.json.gz")=={"x":1}
    assert payload.json_decoding_receipts["kernel.json.gz"]=={"decoded_bytes":8,"decoded_sha256":hashlib.sha256(b'{"x":1}\n').hexdigest()}
    payload["foreign.json.gz"]=payload["kernel.json.gz"]
    with pytest.raises(ValueError):module.read_json(payload,"foreign.json.gz")


@pytest.mark.parametrize("kind",["crc","truncated","trailing","concatenated","header","decoded_cap","duplicate_json","nonfinite_json","claim"])
def test_compressed_scientific_json_rejects_bounded_and_semantic_mutations(module,kind):
    raw=deterministic_gzip(b'{"x":1}')
    if kind=="crc":raw=raw[:-8]+bytes([raw[-8]^1])+raw[-7:]
    elif kind=="truncated":raw=raw[:-1]
    elif kind=="trailing":raw+=b"x"
    elif kind=="concatenated":raw+=raw
    elif kind=="header":raw=raw[:9]+b"\x03"+raw[10:]
    elif kind=="decoded_cap":raw=raw[:-4]+struct.pack("<I",4*1024*1024+1)
    elif kind=="duplicate_json":raw=deterministic_gzip(b'{"x":1,"x":2}')
    elif kind=="nonfinite_json":raw=deterministic_gzip(b'{"x":NaN}')
    else:raw=deterministic_gzip(b'{"hardware_execution":true}')
    with pytest.raises(ValueError):module.read_json({"kernel.json.gz":raw},"kernel.json.gz")


@pytest.mark.parametrize("values",[
    (0,0,1,64,3,0,0,0,0),(0,1,0,64,3,0,0,0,0),(0,1,1,0,3,0,0,0,0),
    (0,1,1,64,3,1,0,0,0),(0,1,1,64,3,0,0,1<<63,0),
    (0,1,1,64,3,0,0,0x7ff0000000000000,0),(0,1,1,64,3,0,0,0x3ff0000000000000,0)])
def test_bad_binary_row_domains(module,values):
    raw,row=block_fixture(module,values)
    with pytest.raises(ValueError):module.decode_draw_block(raw,row,"bad row")


def test_real_saved_packet_and_scope(module,packet,replay):
    study=read_json(packet/"study.json")
    assert replay["source_materialization_replayed"] is True
    assert replay["saved_data_replayed"] is (not study["no_simulation"])
    assert replay["sampling_law_authenticated"] is replay["seed_reauthenticated"] is replay["outcome_history_authenticated"] is False
    assert replay["publication_ready"] is replay["physical_estimation_executed"] is replay["formalization_reproduced"] is False
    assert replay["native_synthesis_calls"]==replay["native_qdk_queries"]==0
    assert replay["maximum_small_source_error"]<=1e-9


def test_default_both_profiles_complete_inference_acceptance(module,packet,replay):
    """The release gate requires the genuine full default, beyond source-only scope."""
    study=read_json(packet/"study.json")
    assert study["no_simulation"] is False
    assert [row["profile"] for row in study["profiles"]]==list(module.PROFILES)
    assert study["seed"]==17
    assert tuple(study["model"][key] for key in ("n_data","z","x","bias","energy_center"))==(1,1.,.25,.125,0.)
    for row in study["profiles"]:
        config=row["configuration"]
        assert module.rational(config["delta"],"default delta")==Fraction(1,8)
        assert module.rational(config["eta"],"default eta")==Fraction(1,2)
        assert module.rational(config["epsilon_A"],"default filter allowance")==Fraction(1,64)
        assert module.rational(config["failure_target"],"default failure")==Fraction(1,10)
        assert config["empirical_requested_batch_samples"]==128 and config["empirical_requested_batches"]==9
        assert row["simulation_performed"] is True
    assert replay["status"]=="source-saved-ready"
    assert replay["saved_data_replayed"] is replay["saved_inference_replayed"] is True
    assert replay["all_profiles_completed_inference"] is True
    assert all(row["inference_complete"] for row in replay["profiles"])


def test_external_pins_precede_any_captured_import(module,packet,monkeypatch):
    def forbidden(*a,**k):raise AssertionError("science imported before external pins")
    monkeypatch.setattr(module,"captured_namespace",forbidden)
    m,z=pins(packet)
    with pytest.raises(ValueError,match="manifest SHA"):module.verify_bundle(packet,"0"*64,z)
    with pytest.raises(ValueError,match="archive SHA"):module.verify_bundle(packet,m,"0"*64)


@pytest.mark.parametrize("bad",[None,True,"","A"*64,"0"*63])
def test_external_pins_are_mandatory_and_canonical(module,packet,bad):
    with pytest.raises(ValueError,match="mandatory"):module.verify_bundle(packet,bad,pins(packet)[1])


@pytest.mark.parametrize("leaf",["spectral_cdf","qcels","phase_safe_qasm"])
def test_unreviewed_science_never_executes(module,copied,monkeypatch,leaf):
    path=copied/("code/src/openquantum/"+leaf+".py");path.write_text(path.read_text()+"\nraise RuntimeError('unsafe source')\n")
    study=read_json(copied/"study.json");study["source_snapshot"]["src/openquantum/"+leaf+".py"]={"bytes":path.stat().st_size,"sha256":sha(path)}
    write_json(copied/"study.json",study);refresh(copied)
    monkeypatch.setattr(module,"captured_namespace",lambda *a,**k:(_ for _ in ()).throw(AssertionError("early import")))
    with pytest.raises(ValueError,match="Unreviewed executable"):module.verify_bundle(copied,*pins(copied))


def test_all_14_source_roles_are_required(module,copied,monkeypatch):
    (copied/"code/src/openquantum/grover.py").unlink();refresh(copied)
    monkeypatch.setattr(module,"captured_namespace",lambda *a,**k:(_ for _ in ()).throw(AssertionError("early import")))
    with pytest.raises(ValueError,match="14-file source closure"):module.verify_bundle(copied,*pins(copied))


@pytest.mark.parametrize("filename,key",[("study.json","whole_environment_attested"),("host-timing.json","hardware_runtime_measured"),("coefficients.json.gz","formal_numeric_premises_proved")])
def test_unsupported_claims_fail_before_science(module,copied,monkeypatch,filename,key):
    path=copied/filename;value=read_json(path);value[key]=True;write_json(path,value);refresh(copied)
    monkeypatch.setattr(module,"captured_namespace",lambda *a,**k:(_ for _ in ()).throw(AssertionError("early import")))
    with pytest.raises(ValueError,match="unsupported evidence claim"):module.verify_bundle(copied,*pins(copied))


@pytest.mark.parametrize("field,value",[("numerator_bits",0),("denominator_bits",True),("float",None)])
def test_self_consistent_packet_false_fraction_metadata(module,copied,monkeypatch,field,value):
    path=copied/"kernel.json.gz";record=read_json(path);record["delta"][field]=value;write_json(path,record);refresh(copied)
    monkeypatch.setattr(module,"captured_namespace",lambda *a,**k:(_ for _ in ()).throw(AssertionError("early import")))
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


@pytest.mark.parametrize("field",["sampler_cell_bits","sampler_bit_work_proxy_upper","data_pairs"])
def test_actual_planned_sampler_and_work_counts_cannot_be_changed(module,copied,field):
    path=copied/"study.json";study=read_json(path);study["profiles"][0]["plan"][field]+=1
    write_json(path,study);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


@pytest.mark.parametrize("field",["completed_pairs","zero_mode_pairs","sampler_bit_count","sampler_comparisons"])
def test_saved_dataset_counters_recomputed(module,copied,field):
    _,_,profile=result_file(copied);path=copied/profile["dataset_index_file"]
    record=read_json(path);record["core_dataset_metadata"][field]+=1
    write_json(path,record);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


def test_incomplete_dataset_cannot_keep_complete_answer(module,copied):
    _,_,profile=result_file(copied);path=copied/profile["dataset_index_file"]
    record=read_json(path);record["core_dataset_metadata"]["status"]="sampler_inconclusive"
    write_json(path,record);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


def test_real_decoder_votes_and_resource_zero_trials_recomputed(module,copied):
    path,envelope,_=result_file(copied);result=envelope["core_result_without_dataset_and_sources"]
    if not result["recovery"].get("queries"):pytest.skip("The supplied real result has no decoder queries.")
    result["recovery"]["queries"][0]["vote"]["decision"]^=1
    write_json(path,envelope);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


@pytest.mark.parametrize("field",["zero_mode_quantum_trials","complete_preparations","initial_wire_resets","primitive_operations_all_occurrences"])
def test_zero_and_all_fresh_occurrence_costs_cannot_be_erased(module,copied,field):
    path,envelope,profile=result_file(copied)
    resources=envelope["core_result_without_dataset_and_sources"]["resources"]
    resources[field]-=1
    write_json(path,envelope);write_json(copied/profile["resources_file"],resources);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


def test_literal_scalar_phase_cannot_be_changed(module,copied):
    classes=read_json(copied/"demo/source-classes.json.gz")["classes"]
    selected=next(row["mode"] for row in classes if row["mode"]<0)
    path=copied/f"demo/circuits/mode-{selected:+04d}-X.json"
    literal=read_json(path);literal["global_phase"]+=.125
    write_json(path,literal);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))


def test_required_partition_arithmetic_is_replayed(module,copied):
    path,envelope,_=result_file(copied)
    envelope["core_result_without_dataset_and_sources"]["recovery"]["required_partition_arithmetic"]["arithmetic_actions"]+=1
    write_json(path,envelope);refresh(copied)
    with pytest.raises(ValueError):module.verify_bundle(copied,*pins(copied))
