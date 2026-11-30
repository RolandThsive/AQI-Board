#!/usr/bin/env python3
"""New independent review utility, NOT original generator. Python 3 stdlib only.
Usage: python audit_exports.py path/to/final.zip [path/to/original_v3.zip]
Counts and metadata only; does not establish solid validity or printability.
"""
import collections, hashlib, io, json, re, sys, zipfile
PALETTE={'OCHRE_YELLOW':'#C98935','CLAY_BROWN':'#995F11','BLACK_WALNUT':'#4F3F24','WHITE_OAK':'#D6CCA3'}

def sha(z,n):
    h=hashlib.sha256()
    with z.open(n) as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def audit(path,original=None):
    results={}
    with zipfile.ZipFile(path) as z:
        results['archive_crc_test']=z.testzip()
        results['files']={n:{'bytes':z.getinfo(n).file_size,'sha256':sha(z,n)} for n in z.namelist()}
        if original:
            with zipfile.ZipFile(original) as o:
                results['original_v3_hash_matches']={n:sha(o,n)==results['files'][n]['sha256'] for n in o.namelist() if n.endswith(('.step','.png','.jpg')) and n in results['files']}
        for stem in ['Panel_1','Panel_2','Panel_3','MasterPanel']:
            counts=collections.Counter(); mins=[float('inf')]*3; maxs=[-float('inf')]*3; groups=collections.Counter(); objmtl=None
            with z.open(stem+'.obj') as f:
                for line in f:
                    if line.startswith(b'v '):
                        coords=list(map(float,line.split()[1:4]));counts['vertices']+=1
                        for j,v in enumerate(coords):mins[j]=min(mins[j],v);maxs[j]=max(maxs[j],v)
                    elif line.startswith(b'f '):counts['faces']+=1
                    elif line.startswith(b'o '):counts['objects']+=1
                    elif line.startswith(b'usemtl '):groups[line.split()[1].decode()]+=1
                    elif line.startswith(b'mtllib '):objmtl=line.split()[1].decode()
            mtl={}; current=None
            for line in z.read(stem+'.mtl').decode().splitlines():
                if line.startswith('newmtl '):current=line.split()[1]
                elif line.startswith('Kd ') and current:mtl[current]='#'+''.join(f'{round(float(v)*255):02X}' for v in line.split()[1:4])
            step_counts=collections.Counter()
            with z.open(stem+'.step') as f:
                for line in f:
                    for t in (b'MANIFOLD_SOLID_BREP(',b'B_SPLINE_CURVE_WITH_KNOTS(',b'PRODUCT('):
                        step_counts[t.decode()[:-1]]+=line.count(t)
            with zipfile.ZipFile(io.BytesIO(z.read(stem+'.3mf'))) as m:
                err=m.testzip(); meta=m.open('3D/3dmodel.model').read(4096).decode()
                mat3=dict(re.findall(r'<base name="([^"]+)" displaycolor="(#[0-9A-Fa-f]{6})[0-9A-Fa-f]{2}"',meta))
            results[stem]={'obj':dict(counts),'material_group_counts':dict(groups),'obj_bounds_mm':[mins,maxs],'mtllib':objmtl,'mtl_palette':mtl,'mtl_matches':mtl==PALETTE,'3mf_palette':mat3,'3mf_matches':mat3==PALETTE,'3mf_crc_test':err,'step_entity_line_counts':dict(step_counts)}
    return results
if __name__=='__main__': print(json.dumps(audit(*sys.argv[1:]),indent=2))
