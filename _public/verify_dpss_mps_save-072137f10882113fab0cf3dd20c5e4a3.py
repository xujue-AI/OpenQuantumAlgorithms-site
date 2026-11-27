"""Bounded standard-library immutable-packet and retained source checks only."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,math,stat,zipfile

LIMIT=32*1024*1024

def read(path,cap=LIMIT):
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or path.is_symlink() or info.st_size>cap:raise ValueError('bounded regular payload required')
    raw=path.read_bytes()
    if len(raw)>cap:raise ValueError('payload grew beyond bound')
    return raw

def verify_saved(directory,manifest_sha256,archive_sha256):
    directory=Path(directory);raw=read(directory/'manifest.json',2*1024*1024)
    if hashlib.sha256(raw).hexdigest()!=manifest_sha256:raise ValueError('manifest anchor differs')
    m=json.loads(raw)
    if m.get('schema')!='openquantum.dpss_mps.packet.v1':raise ValueError('packet schema differs')
    payloads=m['payloads']
    if not isinstance(payloads,dict) or not 1<=len(payloads)<=256:raise ValueError('bounded manifest required')
    total=0
    for name,pin in payloads.items():
        p=PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts:raise ValueError('unsafe payload path')
        b=read(directory/name);total+=len(b)
        if len(b)!=pin['bytes'] or hashlib.sha256(b).hexdigest()!=pin['sha256']:raise ValueError('payload identity differs: '+name)
    if total>LIMIT:raise ValueError('aggregate payload limit exceeded')
    archive=read(directory/'packet.zip')
    if hashlib.sha256(archive).hexdigest()!=archive_sha256:raise ValueError('archive anchor differs')
    with zipfile.ZipFile(directory/'packet.zip') as z:
        names=z.namelist();expected=set(payloads)|{'manifest.json'}
        if len(names)!=len(expected) or set(names)!=expected:raise ValueError('closed archive membership differs')
        for name in names:
            expected_size=len(raw) if name=='manifest.json' else payloads[name]['bytes']
            if z.getinfo(name).file_size!=expected_size or z.read(name)!=read(directory/name):raise ValueError('archive payload differs')
    actual={p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    if actual!=set(payloads)|{'manifest.json','packet.zip'}:raise ValueError('unregistered local payload')
    study=json.loads(read(directory/'study.json',4*1024*1024))
    if len(study['cases'])!=6 or len(study['generated_only_scaling'])!=7 or len(study['retained_confidence_refusals'])!=2:
        raise ValueError('original study cohort differs')
    for case in study['cases']:
        program=json.loads(read(directory/case['name']/'program.json',4*1024*1024))
        result=json.loads(read(directory/case['name']/'result.json',4*1024*1024))
        n=program['data_qubits'];bits=program['phase_bits'];memory=program['memory_qubits'];physical=n+memory
        if program['qubits']!=n+memory+1 or not 0<=memory<=2 or program['system_is_retained_across_clock_rounds'] is not True:
            raise ValueError('three-clock/retained-system contract differs')
        counts={};calls=0;readouts=[];resets=[];feedback=0
        def count(g,k=1):counts[g]=counts.get(g,0)+k
        for op in program['instructions']:
            gate=op['gate']
            if gate=='repeat':
                if op['count']!=1 << op['clock_bit']:raise ValueError('literal power differs')
                calls+=op['count']
                for item in op['body']:count(item['gate'],op['count'])
            elif gate=='feedback':count('rz');count('gphase');count('classical_feedback_evaluation');feedback+=1
            else:count(gate)
            if gate=='measure':readouts.append(op['bit'])
            if gate=='reset':resets.extend(op['wires'])
        if calls!=(1 << bits)-1 or readouts!=list(range(bits)) or feedback!=bits-1:
            raise ValueError('whole readout/access/feedback work differs')
        if resets!=list(range(physical))+[physical]*bits:raise ValueError('reset sequence differs')
        if counts!=program['resources']['per_trial']:raise ValueError('source counts differ')
        if len(result['all_branch_vectors'])!=1 << bits or len(result['all_Born_probabilities'])!=1 << bits:
            raise ValueError('full branch table omitted')
        measured=[];maximum=0.
        for actual,expected in zip(result['all_branch_vectors'],result['independent_branch_vectors']):
            if len(actual)!=1 << n or len(expected)!=1 << n:raise ValueError('system branch dimension differs')
            if any(type(v) not in (int,float) or not math.isfinite(v) for row in actual+expected for v in row):
                raise ValueError('nonfinite or nonnumeric retained amplitude')
            measured.append(math.fsum(x*x+y*y for x,y in actual))
            maximum=max(maximum,max(abs(complex(*a)-complex(*e)) for a,e in zip(actual,expected)))
        if maximum>1e-10 or abs(math.fsum(measured)-1)>1e-10:
            raise ValueError('retained numerical branch correspondence failed')
        if max(abs(a-b) for a,b in zip(measured,result['all_Born_probabilities']))>1e-12:
            raise ValueError('retained Born table differs from retained complex branches')
        if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in result['all_Born_probabilities']):
            raise ValueError('invalid retained Born probability')
        if len(result['three_fresh_saved_CPU_sample_trials']['rows'])!=3:
            raise ValueError('fresh-trial rows omitted')
    return {'status':'immutable_saved_source_and_records_checked','cases':6,'payloads':len(payloads),
            'source_gate_or_kernel_reexecution':False,'native_physical_or_formal_acceptance':False,
            'original_fresh_CPU_trials_retained':18}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True);p.add_argument('--archive-sha256',required=True)
    a=p.parse_args();print(json.dumps(verify_saved(a.bundle,a.manifest_sha256,a.archive_sha256),sort_keys=True))
