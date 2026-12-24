"""Release evidence is separate from the builder's handoff. Does not execute submitted HTML."""
import argparse
import json
from pathlib import Path
import factory as f

IDS = [str(i) for i in range(1,10)]
FILES = ('index.html','handoff.md','desktop.jpg','phone.jpg')
STATES = ('pass','fail','unverified')


def fingerprints(folder):
    return {name:f.digest((folder/name).read_bytes()) for name in FILES}


def validate(doc):
    f.require(isinstance(doc,dict) and isinstance(doc.get('reviewer'),str) and
              doc['reviewer'].strip(), 'Reviewer required')
    f.require(doc.get('comparison') in STATES and isinstance(doc.get('reason'),str)
              and doc['reason'].strip(), 'Missing reference comparison')
    checks=doc.get('checks')
    f.require(isinstance(checks,dict) and sorted(checks)==IDS,'Review all nine IDs')
    for i,result in checks.items():
        f.require(isinstance(result,list) and len(result)==2 and result[0] in STATES
                  and isinstance(result[1],str) and result[1].strip(), 'Missing observation '+i)


def verify_inputs(folder,case,prompts):
    slug,mode,question=case
    prompt=prompts[mode].replace(f.HEADER,'Question = '+question,1)
    meta=f.frozen_input(prompt,mode)
    f.require(json.loads((folder/'input.json').read_text('utf8'))==meta, 'Stale input manifest')
    f.require((folder/'request.txt').read_bytes()==prompt.encode(),'Input does not match the public prompt')
    f.require((folder/'references'/(mode+'.jpg')).read_bytes()==f.reference(mode),'Changed benchmark')
    for name in FILES:
        f.require((folder/name).stat().st_size>0,'Empty artifact '+name)
    for name in FILES[2:]:
        f.require((folder/name).read_bytes().startswith(b'\xff\xd8'),'Expected a JPEG render '+name)
    f.require((folder/'desktop.jpg').read_bytes()!=(folder/'phone.jpg').read_bytes(),
              'Desktop and phone screenshots are identical')
    return meta


def sign(folder,case,prompts,reviewer,checks,reason,comparison):
    # Fingerprints record which evidence was reviewed. They are not proof of quality.
    record={'reviewer':reviewer,'comparison':comparison,'reason':reason,'checks':checks}
    validate(record)
    record['input']=verify_inputs(folder,case,prompts)
    record['files']=fingerprints(folder)
    (folder/'review.json').write_bytes((json.dumps(record,indent=2,ensure_ascii=False)+'\n').encode())


def inspect(folder,case,prompts):
    try:
        metadata=verify_inputs(folder,case,prompts)
        record=json.loads((folder/'review.json').read_text('utf8'))
        validate(record)
        f.require(record.get('files')==fingerprints(folder) and record.get('input')==metadata,
                  'Review predates the current evidence')
        reasons=['check '+i+' '+state for i,(state,_) in record['checks'].items() if state!='pass']
        if record['comparison']!='pass':
            reasons.append('visual comparison '+record['comparison'])
        return reasons
    except (OSError, ValueError) as e:
        return [str(e)]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--cases',type=Path,default=f.HERE/'cases.json')
    parser.add_argument('--record',metavar='CASE',help='Bind a human-reviewed assessment.json to the current artifacts')
    args=parser.parse_args()
    f.build(True)
    cases=json.loads(args.cases.read_text('utf8'))
    f.validate_cases(cases)
    prompts=f.compile_prompts(f.GUIDE.read_text('utf-8-sig'))
    if args.record:
        match=next((case for case in cases if case[0]==args.record),None)
        f.require(match is not None,'Unknown case')
        folder=args.run/match[0]
        record=json.loads((folder/'assessment.json').read_text('utf8'))
        validate(record)
        sign(folder,match,prompts,**record)
        print('Bound review to evidence for',args.record)
        return
    failures=0
    for case in cases:
        reasons=inspect(args.run/case[0],case,prompts)
        print(case[0],', '.join(reasons) if reasons else 'pass')
        failures+=bool(reasons)
    coverage=all(sum(c[1]==mode for c in cases)>=2 for mode in f.MODES)
    if not coverage:
        print('Need at least two different test questions per format.')
    if failures or not coverage:
        raise SystemExit('Draft. Resolve the listed gaps and rerun the affected cases.')
    print('All cases and reference comparisons passed. Publishing is a separate decision.')


if __name__=='__main__':
    main()
