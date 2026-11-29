#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate a fresh bounded spectral-CDF source/data packet, without native work."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import stat
import platform
import time
import types
import zipfile
import gzip
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
CORE_SHA256 = "987ef55dd2e93914804644c4d34dad46c0e8ba0a4b976f8d71c34f9433c6f1da"
ACCESS_SHA256 = "5f0adf67108d667653a6c246bad3fa8b699e884c487b9e510d7d923c3ae96845"
PHASE_SHA256 = "2c82a55b1053bfac9ca89c03724b3a1f9cebe04d4d540e6c6d8d0e72fb37343a"
MAX_PACKET_BYTES = 32*1024*1024
MAX_PACKET_FILES = 4096
MAX_MEMBER_BYTES = 4*1024*1024
LOCKED_VERSIONS = {"qiskit":"2.6.2","numpy":"2.5.4","scipy":"1.18.1","matplotlib":"3.11.2"}
SOURCE_NAMES = (
 "src/openquantum/__init__.py", "src/openquantum/grover.py", "src/openquantum/qcels.py",
 "src/openquantum/phase_safe_qasm.py", "src/openquantum/spectral_cdf.py",
 "scripts/generate_spectral_cdf.py", "scripts/verify_spectral_cdf_saved.py", "tests/test_spectral_cdf.py",
 "tests/test_spectral_cdf_saved.py", "notebooks/spectral_cdf.ipynb", "references/spectral-cdf.bib",
 "requirements-lock.txt", "pyproject.toml", "LICENSE")


def digest(body):return hashlib.sha256(body).hexdigest()


def file_id(value):return (value.st_dev,value.st_ino,value.st_mode,value.st_size,value.st_mtime_ns,value.st_nlink)


def directory_id(path):
 value=path.lstat()
 if not stat.S_ISDIR(value.st_mode):raise ValueError("Packet ancestry must be an ordinary directory")
 return (value.st_dev,value.st_ino,value.st_mode)


def read_regular(path,cap=MAX_MEMBER_BYTES):
 before=path.lstat()
 if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size>cap:
  raise ValueError("Packet member must be bounded ordinary unlinked data")
 descriptor=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
 try:
  if file_id(os.fstat(descriptor))!=file_id(before):raise ValueError("Packet member changed at open")
  chunks=[];size=0
  while True:
   chunk=os.read(descriptor,min(65536,cap+1-size))
   if not chunk:break
   chunks.append(chunk);size+=len(chunk)
   if size>cap:raise ValueError("Packet member exceeds its read cap")
  if file_id(os.fstat(descriptor))!=file_id(before):raise ValueError("Packet member changed during read")
 finally:os.close(descriptor)
 if file_id(path.lstat())!=file_id(before):raise ValueError("Packet member changed after read")
 return b"".join(chunks)


class Packet:
 def __init__(self,directory):
  self.directory=directory;self.files=[];self.bytes=0;self.directories={directory:directory_id(directory)}
  if any(directory.iterdir()):raise ValueError("Output changed before ordinary empty admission")
  for ancestor in directory.parents:self.directories[ancestor]=directory_id(ancestor)
 def parents(self,relative):
  for directory,identity in self.directories.items():
   if directory_id(directory)!=identity:raise ValueError("Packet directory identity changed")
  parent=self.directory
  for part in PurePosixPath(relative).parent.parts:
   parent=parent/part
   if not parent.exists():parent.mkdir()
   identity=directory_id(parent)
   if parent in self.directories and self.directories[parent]!=identity:raise ValueError("Packet parent replaced")
   self.directories[parent]=identity
 def write(self,name,body):
  relative=PurePosixPath(name)
  if relative.is_absolute() or str(relative)!=name or len(relative.parts)>8 or any(part in (".","..") for part in relative.parts):
   raise ValueError("Output requires a canonical bounded packet-relative path")
  if not isinstance(body,bytes):body=body.encode("utf-8")
  if len(body)>MAX_MEMBER_BYTES or len(self.files)>=MAX_PACKET_FILES-1 or self.bytes+len(body)>MAX_PACKET_BYTES:
   raise ValueError("Bounded source packet cap exceeded")
  self.parents(name);target=self.directory.joinpath(*relative.parts)
  with target.open("xb") as handle:handle.write(body)
  self.parents(name)
  if read_regular(target)!=body:raise ValueError("Written packet bytes changed")
  self.files.append(name);self.bytes+=len(body)
 def json(self,name,value):self.write(name,json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n")
 def json_gzip(self,name,value):
  if not name.endswith(".json.gz"):raise ValueError("Compressed scientific records require .json.gz names")
  body=(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
  if len(body)>MAX_MEMBER_BYTES:raise ValueError("Uncompressed scientific JSON exceeds its member cap")
  self.write(name,deterministic_gzip(body))
 def inventory(self,expected):
  self.parents("manifest.json")
  expected=set(expected);actual=set();seen_dirs=set();stack=[self.directory];visited=0
  while stack:
   directory=stack.pop()
   with os.scandir(directory) as entries:
    for item in entries:
     visited+=1
     if visited>2*MAX_PACKET_FILES:raise ValueError("Packet traversal cap exceeded")
     path=Path(item.path);relative=path.relative_to(self.directory).as_posix();mode=path.lstat()
     if stat.S_ISDIR(mode.st_mode):
      if len(path.relative_to(self.directory).parts)>8:raise ValueError("Packet directory depth exceeded")
      seen_dirs.add(relative);stack.append(path)
     elif stat.S_ISREG(mode.st_mode) and mode.st_nlink==1:
      if relative not in expected:raise ValueError("Foreign packet file")
      actual.add(relative)
     else:raise ValueError("Unexpected linked or nonordinary packet member")
  implied={str(parent) for name in expected for parent in PurePosixPath(name).parents if str(parent)!="."}
  if actual!=expected or seen_dirs!=implied:raise ValueError("Packet file/directory closure differs from declared inventory")
  if len(actual)>MAX_PACKET_FILES:raise ValueError("Actual packet file cap exceeded")
  self.parents("manifest.json")



def captured_modules(snapshots):
 prefix="_spectral_cdf_producer_"+digest(snapshots["src/openquantum/spectral_cdf.py"])[:16]
 package=types.ModuleType(prefix);package.__path__=[];package.__package__=prefix;sys.modules[prefix]=package
 for leaf in ("phase_safe_qasm","qcels","spectral_cdf"):
  name=prefix+"."+leaf;relative="src/openquantum/"+leaf+".py"
  module=types.ModuleType(name);module.__package__=prefix;module.__file__=str(ROOT/relative)
  sys.modules[name]=module;setattr(package,leaf,module)
  exec(compile(snapshots[relative],str(ROOT/relative),"exec"),module.__dict__)
 return sys.modules[prefix+".spectral_cdf"]


def archive_packet(packet):
 packet.inventory(packet.files)
 payload={};total=0
 for name in packet.files:
  body=read_regular(packet.directory/name);total+=len(body)
  if total>MAX_PACKET_BYTES:raise ValueError("Actual payload cap exceeded")
  payload[name]=body
 manifest={"schema":"openquantum.spectral_cdf.manifest.v1",
           "files":{name:{"bytes":len(body),"sha256":digest(body)} for name,body in payload.items()},
           "source_frozen_before_after":True,"native_synthesis_calls":0,"native_qdk_queries":0,
           "physical_estimation_executed":False,"private_logs_included":False}
 manifest_bytes=(json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
 packet.write("manifest.json",manifest_bytes);payload["manifest.json"]=manifest_bytes
 archive=packet.directory/"download.zip";packet.parents("download.zip")
 with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED) as handle:
  for name,body in payload.items():
   item=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));item.compress_type=zipfile.ZIP_DEFLATED
   item.external_attr=0o644<<16;handle.writestr(item,body)
 packet.inventory([*payload,"download.zip"])
 archive_bytes=read_regular(archive,MAX_PACKET_BYTES)
 final_payload_bytes=0
 for name,expected in payload.items():
  actual=read_regular(packet.directory/name)
  if actual!=expected:raise ValueError("Final payload changed from retained archive bytes")
  final_payload_bytes+=len(actual)
 if final_payload_bytes+len(archive_bytes)>MAX_PACKET_BYTES:
  raise ValueError("Combined actual payload plus download cap exceeded; preserve failed packet")
 packet.inventory([*payload,"download.zip"])
 return {"manifest_sha256":digest(manifest_bytes),"archive_sha256":digest(archive_bytes),
         "files":len(payload)+1,"payload_bytes":final_payload_bytes,"archive_bytes":len(archive_bytes)}


DRAW_LAYOUT = "<hbbBHQQQQ"
DRAW_STRUCT = struct.Struct(DRAW_LAYOUT)
DRAW_KEYS = frozenset({"pair_index", "used_bits", "prefix_hex", "comparison_count", "X_uniform_hex", "Y_uniform_hex"})


def canonical_unsigned_hex(text, bits):
 if not isinstance(text,str) or len(text)>2+(bits+3)//4:
  raise ValueError("Bounded canonical unsigned hexadecimal draw required")
 value=int(text,16)
 if value<0 or value.bit_length()>bits or hex(value)!=text:
  raise ValueError("Draw is not canonical bounded unsigned hexadecimal")
 return value


def uniform_binary64_bits(text):
 if not isinstance(text,str) or len(text)>32:
  raise ValueError("Bounded canonical float.hex uniform required")
 value=float.fromhex(text)
 if (not math.isfinite(value) or not 0<=value<1 or value.hex()!=text
     or (value==0 and math.copysign(1,value)<0)):
  raise ValueError("Outcome uniform must be canonical nonnegative binary64 below one")
 return struct.unpack("<Q",struct.pack("<d",value))[0]


def complete_draw_rows(modes, X, Y, draws, offset=0):
 """Losslessly store every completed pair and its original random witnesses."""
 if not len(modes)==len(X)==len(Y)==len(draws) or len(modes)*DRAW_STRUCT.size>MAX_MEMBER_BYTES:
  raise ValueError("Complete bounded draw block requires joined columns")
 encoded=bytearray()
 for index,(mode,x,y,draw) in enumerate(zip(modes,X,Y,draws)):
  if (type(mode) is not int or not -256<=mode<=256 or type(x) is not int or x not in (-1,1)
      or type(y) is not int or y not in (-1,1) or type(draw) is not dict or set(draw)!=DRAW_KEYS):
   raise ValueError("Unexpected complete draw row shape")
  if type(draw["pair_index"]) is not int or draw["pair_index"]!=offset+index:
   raise ValueError("Original pair index cannot be silently replaced")
  bits=draw["used_bits"];comparisons=draw["comparison_count"]
  if type(bits) is not int or not 0<=bits<=128 or type(comparisons) is not int or not 0<=comparisons<=65535:
   raise ValueError("Draw bit/comparison field exceeds its codec domain")
  prefix=canonical_unsigned_hex(draw["prefix_hex"],128)
  if prefix.bit_length()>bits:raise ValueError("Prefix exceeds its consumed-bit count")
  xu=uniform_binary64_bits(draw["X_uniform_hex"]);yu=uniform_binary64_bits(draw["Y_uniform_hex"])
  encoded.extend(DRAW_STRUCT.pack(mode,x,y,bits,comparisons,prefix>>64,prefix&((1<<64)-1),xu,yu))
 return bytes(encoded)


def write_complete_draw_block(packet,name,modes,X,Y,draws,offset=0):
 body=complete_draw_rows(modes,X,Y,draws,offset)
 shuffled=b"".join(body[column::DRAW_STRUCT.size] for column in range(DRAW_STRUCT.size))
 encoded=deterministic_gzip(shuffled)
 packet.write(name,encoded)
 return {"schema":"openquantum.spectral_cdf.draw_block.v2","file":name,
         "encoding":"gzip-byte-shuffle-fixed-little-endian","struct":DRAW_LAYOUT,"record_bytes":DRAW_STRUCT.size,
         "records":len(modes),"start_pair_index":offset,"raw_bytes":len(body),"raw_sha256":digest(body),
         "shuffled_sha256":digest(shuffled),"byte_shuffle_columns":DRAW_STRUCT.size,
         "byte_shuffle_order":"column-major, inverse out[column::39]=in[column*rows:(column+1)*rows]",
         "source_prefix_hex_format":"canonical_unsigned",
         "outcome_uniform_encoding":"exact_IEEE754_binary64_little_endian_bits",
         "source_uniform_hex_format":"python_float.hex",
         "gzip_header":"single_member_no_extra_name_comment_mtime0_level9_OS255",
         "all_source_columns_and_draw_fields_retained":True}


def deterministic_gzip(body):
 encoded=bytearray(gzip.compress(body,compresslevel=9,mtime=0))
 if encoded[:9]!=b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02":
  raise ValueError("Unexpected deterministic gzip header")
 encoded[9]=255;encoded=bytes(encoded)
 return encoded


def write_dataset(packet,prefix,dataset):
 """Chunked storage preserves completed pairs and every final abort record."""
 if type(dataset) is not dict:
  raise ValueError("Dataset must be an ordinary source record")
 columns={key:dataset[key] for key in ("modes","X","Y","draws")}
 if any(type(value) is not list for value in columns.values()):
  raise ValueError("Ordinary joined dataset columns required")
 rows=len(columns["modes"])
 if (not rows==len(columns["X"])==len(columns["Y"]) or type(dataset.get("completed_pairs")) is not int
     or dataset["completed_pairs"]!=rows):
  raise ValueError("Stored completed-pair count differs from actual columns")
 if not rows<=len(columns["draws"])<=rows+1:
  raise ValueError("At most one final unresolved draw may follow complete pairs")
 final=columns["draws"][rows:]
 if final:
  if (dataset.get("status")!="sampler_inconclusive" or final[0]!=dataset.get("abort")
      or final[0].get("pair_index")!=rows):
   raise ValueError("Retain the unique abort draw exactly after all completed pairs")
 elif dataset.get("abort") is not None:
  raise ValueError("Abort metadata requires its retained final unresolved draw")
 size=dataset.get("batch_samples")
 if type(size) is not int or not 1<=size<=65536:
  raise ValueError("Batch size exceeds its admitted storage domain")
 blocks=[]
 for offset in range(0,rows,size):
  end=min(offset+size,rows);name=f"{prefix}/data/batch-{offset//size:04d}.bin.gz"
  block=write_complete_draw_block(packet,name,columns["modes"][offset:end],columns["X"][offset:end],
                                  columns["Y"][offset:end],columns["draws"][offset:end],offset)
  block["forms_complete_batch"]=end-offset==size;blocks.append(block)
 metadata={key:value for key,value in dataset.items() if key not in columns}
 index={"schema":"openquantum.spectral_cdf.dataset_index.v2","core_dataset_metadata":metadata,
        "complete_pair_columns_stored":rows,"blocks":blocks,
        "unencoded_final_draws":columns["draws"][rows:],
        "partial_last_batch_retained":bool(rows%size),
        "incomplete_schedule_requires_inconclusive_replay":dataset.get("status")!="complete",
        "scientific_and_inference_replay_required":True}
 name=f"{prefix}/dataset-index.json";packet.json(name,index)
 return name


def capture_result(packet,prefix,result,source_file):
 index=write_dataset(packet,prefix,result["dataset"])
 resources_file=f"{prefix}/resources.json";result_file=f"{prefix}/results.json.gz"
 packet.json(resources_file,result["resources"])
 packet.json_gzip(result_file,{"schema":"openquantum.spectral_cdf.captured_result.v1",
  "core_result_without_dataset_and_sources":{k:v for k,v in result.items() if k not in ("dataset","source_classes")},
  "dataset_index_file":index,"source_classes_file":source_file})
 return {"profile":result["configuration"]["profile"],"configuration":result["configuration"],
         "plan":result["plan"],"result_file":result_file,"resources_file":resources_file,
         "dataset_index_file":index,"simulation_performed":True,
         "status":result["status"],"energy_answer":result.get("energy_answer")}


def main(argv=None):
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--output-dir",type=Path,default=ROOT/"assets/generated/spectral-cdf")
 parser.add_argument("--n-data",type=int,default=1)
 parser.add_argument("--seed",type=int,default=17)
 parser.add_argument("--batch-samples",type=int,default=128)
 parser.add_argument("--batches",type=int,default=9)
 parser.add_argument("--profile",choices=("both","original","conditional"),default="both")
 parser.add_argument("--no-simulation",action="store_true")
 parser.add_argument("--no-scaling",action="store_true")
 args=parser.parse_args(argv)
 if tuple(sys.version_info[:3])!=(3,12,14):raise ValueError("Use locked Python3.12.14")
 for name,version in LOCKED_VERSIONS.items():
  if importlib.metadata.version(name)!=version:raise ValueError("Locked package version mismatch")
 if not args.no_simulation and args.n_data>4:parser.error("Separate dense simulator cap: use --no-simulation")
 if not args.no_scaling and args.n_data!=1:parser.error("Frozen width sweep uses n1; use --no-scaling")
 if args.output_dir.is_symlink():parser.error("Use a fresh ordinary output directory")
 output=args.output_dir.resolve()
 if output.exists() and (not output.is_dir() or any(output.iterdir())):parser.error("Prior packets are immutable: use a fresh directory")
 snapshots={name:read_regular(ROOT/name) for name in SOURCE_NAMES}
 before={name:{"bytes":len(body),"sha256":digest(body)} for name,body in snapshots.items()}
 for name,pin in (("spectral_cdf",CORE_SHA256),("qcels",ACCESS_SHA256),("phase_safe_qasm",PHASE_SHA256)):
  if not isinstance(pin,str) or before["src/openquantum/"+name+".py"]["sha256"]!=pin:
   raise ValueError("Science source requires its independently reviewed frozen bytes")
 started=time.perf_counter();cdf=captured_modules(snapshots)
 cdf.bounded_int(args.seed,0,(1<<63)-1,"seed")
 model=cdf.CDFModel(args.n_data)
 names=("original_batch_majority","full_tree_conditional") if args.profile=="both" else (
        "original_batch_majority" if args.profile=="original" else "full_tree_conditional",)
 configs=[cdf.CDFConfig(profile=name,batch_samples=args.batch_samples,batches=args.batches) for name in names]
 kernel=cdf.choose_filter_degree(configs[0]);coefficients=cdf.represent_coefficients(kernel)
 plans=[cdf.plan_workload(model,coefficients,config) for config in configs]
 if sum(plan["data_pairs"] for plan in plans)>cdf.DEFAULT_CAPS.total_pairs:
  parser.error("Combined profile pair cap exceeded; prescribed counts cannot be reduced")
 preflight={"source_snapshot_bytes":sum(len(body) for body in snapshots.values()),
  "complete_profile_pairs":sum(plan["data_pairs"] for plan in plans),
  "complete_draw_raw_bytes":DRAW_STRUCT.size*sum(plan["data_pairs"] for plan in plans),
  "largest_uncompressed_draw_block_bytes":DRAW_STRUCT.size*max(plan["batch_samples"] for plan in plans),
  "maximum_draw_blocks":sum(plan["batches"] for plan in plans),
  "conservative_packet_files":4*len(coefficients.modes)+sum(plan["batches"] for plan in plans)+len(SOURCE_NAMES)+128,
  "final_compressed_envelope_cap_still_required":True,
  "preflight_certifies_final_compressed_size":False,"packet_cap_is_peak_RAM_claim":False}
 if (preflight["source_snapshot_bytes"]>MAX_PACKET_BYTES
     or preflight["largest_uncompressed_draw_block_bytes"]>MAX_MEMBER_BYTES
     or preflight["conservative_packet_files"]>MAX_PACKET_FILES):
  parser.error("Source/block/file retention preflight refused before data sampling")
 output.mkdir(parents=True,exist_ok=True);packet=Packet(output)
 source_file="demo/source-classes.json.gz"
 def capture(j,quadrature,qasm,literal):
  stem=f"demo/circuits/mode-{j:+04d}-{quadrature}"
  packet.write(stem+".qasm",qasm);packet.json(stem+".json",literal)
 sources=cdf.materialize_trial_classes(model,coefficients,capture=capture)
 packet.json_gzip(source_file,sources)
 packet.json_gzip("kernel.json.gz",kernel.record());packet.json_gzip("coefficients.json.gz",coefficients.record())
 profiles=[];datasets={};resource_map={};main_result=None;histograms={}
 from collections import Counter
 for config,plan in zip(configs,plans):
  prefix="original" if config.profile=="original_batch_majority" else "conditional"
  if args.no_simulation:
   profiles.append({"profile":config.profile,"configuration":config.record(),"plan":plan,
     "result_file":None,"resources_file":None,"dataset_index_file":None,
     "simulation_performed":False,"status":"source_classes_only","energy_answer":None})
   continue
  result=cdf.simulate_cdf(model,config,seed=args.seed)
  if result["source_classes"]!=sources or result["kernel"]!=kernel.record() or result["coefficients"]!=coefficients.record():
   raise ArithmeticError("Repeated source/filter construction differs from retained common source")
  profiles.append(capture_result(packet,prefix,result,source_file))
  datasets[config.profile]=result["dataset"]
  resource_map[config.profile]=result["resources"]
  histograms[config.profile]=dict(Counter(result["dataset"]["modes"]))
  if config.profile=="original_batch_majority" or main_result is None:main_result=result
 scaling=[]
 if not args.no_scaling:
  for width in (1,2,4,8,16,32):
   current=cdf.CDFModel(width,z=model.z,x=model.x,bias=model.bias,energy_center=model.energy_center)
   current_sources=cdf.materialize_trial_classes(current,coefficients)
   row={"n_data":width,"model":current.record(),"source_classes":current_sources,
     "plans":[cdf.plan_workload(current,coefficients,config) for config in configs],
     "profile_occurrence_resources":{name:cdf.count_complete_schedule(current,dataset,current_sources)
                                     for name,dataset in datasets.items()},
     "source_class_materialization_only":True,"same_signed_modes_and_multiplicities":bool(datasets),
     "wider_inference_simulation_performed":False,"fixed_accuracy_success_validated":False,
     "physical_estimation_executed":False,"full_repeated_schedule_materialized":False,
     "source_classes_file":f"scaling/n{width}/source-classes.json.gz",
     "source_witness_files":{}}
   packet.json_gzip(row["source_classes_file"],current_sources)
   del row["source_classes"]
   if width!=1:
    j=next(j for j in coefficients.modes if j<0)
    for quadrature in ("X","Y"):
     lowered=cdf.qcels.lower_trial(cdf.build_trial(current,j,quadrature))
     stem=f"scaling/n{width}/source-only-{quadrature}"
     packet.write(stem+".qasm",cdf.dumps_phase_safe(lowered,max_qubits=33,max_operations=20000))
     packet.json(stem+".json",cdf.literal_trial_record(lowered))
     row["source_witness_files"][quadrature]={"mode":j,"qasm":stem+".qasm","literal":stem+".json"}
   scaling.append(row)
  packet.json_gzip("scaling.json.gz",scaling)
 import numpy as np
 import matplotlib
 matplotlib.use("Agg");matplotlib.rcParams["svg.hashsalt"]="openquantum-spectral-cdf"
 import matplotlib.pyplot as plt
 from io import StringIO
 def save(figure,name):
  text=StringIO();figure.savefig(text,format="svg",bbox_inches="tight",metadata={"Date":None});plt.close(figure)
  packet.write(name,text.getvalue())
 selected=next((j for j in (main_result["dataset"]["modes"] if main_result else ()) if j<0),
               next(j for j in coefficients.modes if j<0))
 save(cdf.build_trial(model,selected,"Y").draw(output="mpl",fold=-1),"circuit.svg")
 packet.json("circuit-figure.json",{"schema":"openquantum.spectral_cdf.circuit_figure.v1",
  "figure_file":"circuit.svg","mode":selected,"quadrature":"Y",
  "requested_time":cdf.rational_record(selected*model.tau),"applied_time_hex":float(selected*model.tau).hex(),
  "sampled_member":main_result is not None and selected in main_result["dataset"]["modes"],
  "source_files":{"qasm":f"demo/circuits/mode-{selected:+04d}-Y.qasm",
                  "literal":f"demo/circuits/mode-{selected:+04d}-Y.json"},
  "additional_dataset_trials":0,"purpose":"visualization_of_retained_source_class"})
 mode_grid=list(coefficients.modes);law=[mass/coefficients.total_mass for j,mass in coefficients.masses]
 fig,axis=plt.subplots(figsize=(7,3))
 axis.plot(mode_grid,law,label="Actual represented coefficient-magnitude law")
 for name,histogram in histograms.items():
  size=sum(histogram.values())
  if size:axis.plot(mode_grid,[histogram.get(j,0)/size for j in mode_grid],".",label=name)
 axis.set(xlabel="Signed Fourier mode J",ylabel="Probability / observed frequency");axis.legend(fontsize=8)
 save(fig,"modes.svg")
 figure_work={"grid_points":0,"real_sample_terms":0,"sines":0,"cosines":0,
              "reference_fourier_terms":0,"reference_spectral_terms":0,
              "excluded_from_algorithmic_recovery_ledger":True}
 if (main_result is not None and main_result["dataset"]["status"]=="complete"
     and main_result["resources"]["inference_eligible"]):
  reference=main_result["independent_reference"];dataset=main_result["dataset"]
  # Bound optional visualization work independently; never reduce source data.
  points=min(241,cdf.DEFAULT_CAPS.query_terms//max(1,len(dataset["modes"])))
  grid=np.linspace(-math.pi/3,math.pi/3,points);table=coefficients.complex_coefficients()
  empirical=[];ideal=[];true=[]
  for point in grid:
   report=cdf.evaluate_real_batches(coefficients,dataset,float(point))
   empirical.append(math.fsum(report["real_batch_means"])/len(report["real_batch_means"]))
   value=0.0
   for energy,weight in zip(reference["energies"],reference["weights"]):
    argument=float(point)-float(model.tau)*(energy-model.energy_center)
    value+=weight*math.fsum((cj*np.exp(1j*j*argument)).real for j,cj in table.items())
    figure_work["reference_fourier_terms"]+=len(table)
    figure_work["reference_spectral_terms"]+=1
   ideal.append(value);true.append(cdf.independent_cdf(model,model.energy_center+float(point)/float(model.tau)))
   figure_work["real_sample_terms"]+=report["sample_terms"]
   figure_work["sines"]+=report["phasor_sine_evaluations"];figure_work["cosines"]+=report["phasor_cosine_evaluations"]
  figure_work["grid_points"]=len(grid)
  fig,axis=plt.subplots(figsize=(7,3.3));axis.plot(grid,empirical,label="Seeded real estimator, all batches")
  axis.plot(grid,ideal,"--",label="Ideal filtered spectral CDF");axis.plot(grid,true,":",label="Independent spectral CDF")
  axis.set(xlabel="Normalized energy threshold",ylabel="Real signed CDF estimate");axis.legend(fontsize=8)
  save(fig,"cdf.svg")
 summary=["# Bounded spectral-CDF experiment","",
  "| Profile | Pairs | Fresh preparations/readouts | Zero-mode trials | Source primitives over all occurrences | Result |",
  "|---|---:|---:|---:|---:|---|"]
 for row in profiles:
  if row["simulation_performed"]:
   dataset=datasets[row["profile"]];resources=resource_map[row["profile"]]
   summary.append(f"| {row['profile']} | {dataset['completed_pairs']} | {resources['complete_preparations']} | {resources['zero_mode_quantum_trials']} | {resources['primitive_operations_all_occurrences']} | {row['status']} |")
 summary.extend(["","Both X and Y require a fresh preparation, reset and flag readout even at J=0. Sampled packets include the exact represented-coefficient law and all retained draws in a lossless bounded format. Full-tree counts are computed from their declared uniform-tree allocation; they are never reduced to fit the packet or execution caps.","",
  ("Only source classes were generated. No sampled dataset, recovery or empirical answer was executed in this packet." if args.no_simulation else "Results are seeded draws from checked ideal circuit laws. The original profile is empirical; the full-tree profile retains unresolved uniform numerical and independence premises."),"",
  "No source theorem, physical estimate, hardware confidence or formal proof is transferred. Source, block and file counts are preflighted; the actual combined compressed payload and ZIP cap is checked at final closure. This artifact cap is not a peak-RAM bound or a guarantee that every request will fit. Preserve a refused capture privately.","",
  "Wide rows regenerate source classes. When sampled datasets exist, they replay the same sampled multiplicities. They do not execute wider inference or establish matched accuracy and success. Continuous rotations have not been synthesized; protected classical latency, physical encoding/reset/readout, factories, routing and idle faults are excluded.",""])
 packet.write("summary.md","\n".join(summary))
 packet.json("study.json",{"schema":"openquantum.spectral_cdf.study.v1","model":model.record(),
  "profiles":profiles,"kernel_file":"kernel.json.gz","coefficients_file":"coefficients.json.gz",
  "source_classes_file":source_file,"scaling_file":"scaling.json.gz" if scaling else None,
  "scaling_rows":len(scaling),"seed":args.seed,"no_simulation":args.no_simulation,
  "retention_preflight":preflight,
  "source_snapshot":before,"python_patch":platform.python_version(),
  "compression_runtime":{"python_patch":platform.python_version(),
   "zlib_build":zlib.ZLIB_VERSION,"zlib_runtime":zlib.ZLIB_RUNTIME_VERSION,
   "applies_to_all_draw_blocks":True,"whole_environment_attested":False},
  "versions":{name:importlib.metadata.version(name) for name in LOCKED_VERSIONS},
  "primary_methods_sources":["PRX Quantum3,010318(2022); DOI10.1103/PRXQuantum.3.010318","arXiv2102.11340v2,submitted2022-02-03"],
  "source_module_execution_reported":"captured entry bytes","whole_environment_attested":False,
  "source_commit":None,"source_commit_certificate":False,"upstream_author_code_adopted":False,
  "source_theorem_transferred":False,"uniform_numeric_premises_proved":False,
  "hardware_confidence_claimed":False,"formalization_reproduced":False,
  "physical_estimation_executed":False,"native_synthesis_calls":0,"native_qdk_queries":0})
 packet.json("host-timing.json",{"generation_stage_seconds":time.perf_counter()-started,
  "clock_excludes_interpreter_argument_and_source_admission":True,"figure_work":figure_work,
  "hardware_runtime_measured":False,"whole_invocation_timing_claimed":False})
 packet.write("README.md","""# Bounded original spectral-CDF source packet

Use locked Python3.12.14. From the extracted packet run
`PYTHONPATH=code/src python -m pytest -q code/tests/test_spectral_cdf.py -c code/pyproject.toml`.
`python code/scripts/generate_spectral_cdf.py --output-dir FRESH_DIRECTORY` regenerates the default original and full-tree profiles at all prescribed counts. Use a fresh output directory; preserve prior failures. Place the original download.zip beside manifest.json for the saved reader and supply both independently trusted SHA256 pins.

When sampled profiles are present, complete draw blocks store exact signed modes/outcomes, original prefix bits and binary64 X/Y uniforms. The39-byte rows are reversibly transposed into byte columns before deterministic gzip; every original field is restored on read. Large scientific JSON records have explicit .json.gz names and bounded single-member gzip, preserving their exact JSON bytes. Their data are classical seeded outcomes of checked ideal circuit laws. All J=0 experiments retain two fresh preparations and readouts. Source-only packets have no dataset or recovery acceptance. Sources are literal controlled onsite/scalar accesses with explicit binary conversion records. The actual finite signed kernel, affine coefficient adjustment, declared rational pi realization and its own coefficient-norm sampler are documented. Recovery uses real signed means and strict majority comparisons, with a separate conservative complete-tree confidence allocation. Uniform numerical and ideal-independence premises remain unproved; the source's adaptive finite theorem is not transferred. Raw block/file/source retention is preflighted; final combined compressed payload/manifest/ZIP bytes must pass their actual32MiB cap. This is not a hard peak-RAM or always-fitting-request guarantee. Failed captures remain private and immutable.

Qiskit2.6.2, NumPy2.5.4, SciPy1.18.1 and Matplotlib3.11.2 are used from the lock. Original MIT code and figures reuse the project's frozen QCELS access primitive and phase-preserving exporter, without adopting upstream CDF code. Papers and exact package repositories/licenses are credited by the chapter and included bibliography. The model is classically easy and fast-forwardable; no advantage is claimed. Source classes and repeated occurrence costs are distinct. Wide source rows do not certify wide inference or matched accuracy/success. No arbitrary-rotation synthesis, surface-code estimate, QDK/native/GPU/device execution or Lean proof occurs. Protected classical sampling/control, physical faults/reset/readout latency, factories, routing and idle exposure remain unpriced. Static documentation runs without a Python backend; optional interactive notebook controls require a kernel.
""")
 for name in SOURCE_NAMES:packet.write("code/"+name,snapshots[name])
 if any(read_regular(ROOT/name)!=body for name,body in snapshots.items()):
  raise RuntimeError("Source changed during capture; preserve this failed packet")
 if any(read_regular(output/"code"/name)!=body for name,body in snapshots.items()):
  raise RuntimeError("Captured source copies differ from admitted entry bytes")
 print(json.dumps({"status":"generated",**archive_packet(packet),"native_synthesis_calls":0,
                   "native_qdk_queries":0,"physical_estimation_executed":False}))


if __name__=="__main__":main()
