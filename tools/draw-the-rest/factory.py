"""Build the prompts and prepare independent test inputs. Python 3.10+, stdlib."""
from pathlib import Path
import argparse
import hashlib
import html
import io
import json
import re
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
POST = ROOT / 'draw-the-rest'
GUIDE = ROOT / 'llms.txt'
MODES = ('Diagram', 'Animation', 'Game')
SHARED = ('Before drawing', 'Art direction', 'Verdict log', 'Nine checks before delivery', 'Handoff')
HEADER = 'Topic = [TOPIC]\nQuestion = [QUESTION]'
TITLE = '# Draw the rest — instructions for agents'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse(raw):
    title, *blocks = raw.strip().split('\n## ')
    keys = [b.partition('\n\n')[0] for b in blocks]
    require(title.startswith(TITLE + '\n\n'), 'Unexpected guide heading')
    require(keys == [*SHARED[:2], *MODES, *SHARED[2:]], 'Missing, repeated or reordered sections')
    parts = {k: b.partition('\n\n')[2].strip() for k, b in zip(keys, blocks)}
    require(all(parts.values()), 'A section is empty')
    require(re.findall(r'^(\d+)\. ', parts[SHARED[3]], re.M) == list('123456789'), 'Expected checks 1–9 in order')
    verdicts = re.findall(r'^V(\d+) — ', parts[SHARED[2]], re.M)
    require(len(verdicts) >= 8 and verdicts == [str(i+1) for i in range(len(verdicts))],
            'Keep the original eight verdicts and number additions consecutively')
    intro = title.split('\n\n', 1)[1]
    require('\n\nDeliver ' in intro, 'Missing deliverable')
    return intro, parts


def compile_prompts(raw):
    intro, parts = parse(raw)
    result = {}
    for mode in MODES:
        text = f'Create one {mode.lower()}. Use a topic, a question or both. Infer what is missing. Ignore unfilled placeholders.'
        text += '\n\n' + intro[intro.index('Deliver '):]
        for k, v in parts.items():
            if k in MODES and k != mode:
                continue
            v = v.replace('references/Diagram.jpg, references/Animation.jpg or references/Game.jpg', f'references/{mode}.jpg')
            text += f'\n\n## {k}\n\n{v}'
        result[mode] = HEADER + '\n\n' + text
    return result


def reference(mode):
    return (POST / 'references' / (mode+'.jpg')).read_bytes()


def frozen_input(prompt, mode):
    image = reference(mode)
    return {'format': mode, 'prompt_sha256': digest(prompt.encode()),
            'reference_sha256': digest(image), 'guide_sha256': digest(GUIDE.read_text('utf-8-sig').encode())}


def validate_cases(cases):
    require(isinstance(cases,list) and cases,'Empty suite')
    names, tasks = set(), set()
    for slug,mode,question in cases:
        require(re.fullmatch('[a-z0-9-]+',slug) and mode in MODES,'Bad case name or mode')
        require(question.strip() and question.strip()==question and len(question.splitlines())==1,'Bad question')
        key = (mode, question.casefold())
        require(slug not in names and key not in tasks,'Duplicate case')
        names.add(slug)
        tasks.add(key)


def prepare(folder, cases, prompts):
    validate_cases(cases)
    require(not folder.exists(), 'Use a fresh output directory to protect previous results')
    for slug, mode, question in cases:
        case = folder / slug
        (case/'references').mkdir(parents=True)
        prompt = prompts[mode].replace(HEADER, 'Question = ' + question, 1)
        (case/'request.txt').write_bytes(prompt.encode())
        (case/'references'/(mode+'.jpg')).write_bytes(reference(mode))
        metadata = frozen_input(prompt, mode)
        (case/'input.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
        print(slug, mode, metadata['prompt_sha256'][:12])

def html_text(text):
    return html.escape(text, quote=False)


def formatted(raw):
    """Static HTML for readers and agents without JavaScript."""
    sections = []
    for i, block in enumerate(raw.strip().split('\n## ')):
        title, body = block.strip().split('\n\n', 1)
        title = title if i else 'What to make'
        paragraphs = []
        for line in body.splitlines():
            if line:
                content = re.sub(r'^((?:V\d+ — |\d+\. )[^.]+\.)', r'<strong>\1</strong>', html_text(line))
                paragraphs.append('<p>'+content+'</p>')
        sections.append(f'<details><summary data-n="{i+1:02d}">{html_text(title)}</summary><div>\n'
                        +'\n'.join(paragraphs)+'\n</div></details>')
    return '\n'.join(sections)


def javascript(data):
    # A literal closing script tag or a user's dollar sign must survive the round trip.
    return json.dumps(data, ensure_ascii=False).replace('<', r'\u003c').replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')


LOCKSTITCH = ROOT/'for-agents/references/Lockstitch.jpg'
VERDICT = ('V9 — Show the hidden mechanism. Follow the amber thread under the cloth. '
           'As the needle rises, the hook catches the open loop. In the replay the hook arrives late. '
           'The needle still rises, but the threads stay separate. '
           'Keep one landmark through a cutaway, preserve the identity of each part and let a missed interaction explain the result. '
           'For animations, compare references/Lockstitch.jpg with the compaction example in references/Animation.jpg. '
           'Use the comparison that suits your topic.')

def agent_brief(text):
    anchor = '## Nine checks before delivery'
    require(text.count(anchor)==1 and 'V9 —' not in text, 'Check agent-only verdict numbering')
    return text.replace(anchor, VERDICT+'\n\n'+anchor).replace(
        'https://wandersonmo.github.io/draw-the-rest/.', 'https://wandersonmo.github.io/for-agents/agent-kit.zip.')

def kit(prompts, *, agents=False):
    stream = io.BytesIO()
    def fixed(path):
        entry=zipfile.ZipInfo(path)
        entry.create_system=0
        return entry
    with zipfile.ZipFile(stream, 'w') as z:
        for name, text in prompts.items():
            z.writestr(fixed(name+'.txt'), text)
            z.writestr(fixed('references/'+name+'.jpg'), reference(name))
        if agents:
            z.writestr(fixed('references/Lockstitch.jpg'), LOCKSTITCH.read_bytes())
        z.writestr(fixed('after-first-draft/review.txt'), (HERE/'review.txt').read_text('utf8'))
    return stream.getvalue()


def validate_anchors(article, prompts):
    notes = article.split('const annotations={',1)[1].split('const formatNames',1)[0]
    for name, count in zip(MODES, (5,9,5)):
        section = notes.split(name+':[',1)[1].split('\n ]',1)[0]
        anchors = re.findall(r"\['([^']+)','(?:Frame|Layout|Motion|Check)',\[",section)
        require(len(anchors)==count, name+' has missing annotations')
        occupied = set()
        for key in anchors:
            require(key in prompts[name], f'{name} lost the highlight {key!r}')
            start = prompts[name].index(key)
            span = set(range(start,start+len(key)))
            require(not occupied & span, 'Overlapping highlight '+key)
            occupied.update(span)


def outputs():
    raw = GUIDE.read_text('utf-8-sig')
    prompts = compile_prompts(raw)
    article = (POST/'index.html').read_text('utf-8')
    article, n = re.subn(r'^const templates=.*$', lambda _: 'const templates='+javascript(prompts),
                         article, flags=re.M)
    require(n==1, 'Expected a single embedded prompt library')
    validate_anchors(article, prompts)
    require('href="../for-agents/index.html"' in article and 'llms.txt' in article,
            'Missing Draw the rest agent entry point')
    home = (ROOT/'index.html').read_text('utf8')
    require('for-agents/' not in home, 'Keep the agent button inside Draw the rest')
    fonts = '\n'.join(line for line in home.splitlines() if 'https://fonts.' in line)
    archive = kit(prompts)
    review = (HERE/'review.txt').read_text('utf8').encode()
    agent_raw = agent_brief(raw)
    agent_prompts = dict(prompts, Animation=agent_brief(prompts['Animation']))
    agent_archive = kit(agent_prompts, agents=True)
    version = digest(agent_raw.encode()+agent_archive)[:10]
    page = (HERE/'guide.html').read_text('utf8')
    values = {'fonts': fonts, 'rev': version, 'sections': formatted(agent_raw),
              'templates': javascript({'':agent_raw, **agent_prompts})}
    for key in values:
        require(page.count('@@'+key)==1, 'Guide template marker '+key)
    page = re.sub(r'@@(\w+)', lambda m: values[m[1]],page)
    md = ('# Draw the rest\n\nEdit the topic or question at the top. Attach the matching image from '
          '[the kit](Draw-the-Rest-templates.zip) when your agent accepts images. '
          'After the first draft, give a fresh agent the same task, the lesson and '
          '[the review instructions](../for-agents/review.txt).\n\n')
    md += '\n\n'.join(f'## {name}\n\n'+'~~~text\n'+value+'\n~~~' for name,value in prompts.items())+'\n'
    return {ROOT/'for-agents/agent-kit.zip':agent_archive, ROOT/'for-agents/llms.txt':agent_raw.encode(),
            ROOT/'for-agents/review.txt':review, POST/'index.html': article.encode(), ROOT/'for-agents/index.html':page.encode(),
            POST/'Draw-the-Rest-templates.md':md.encode(), POST/'Draw-the-Rest-templates.zip':archive}


def build(check):
    stale=[]
    for path, expected in outputs().items():
        existing = path.read_bytes() if path.exists() else b''
        if path.suffix != '.zip':
            existing = existing.replace(b'\r\n',b'\n')
        if expected == existing:
            continue
        stale.append(str(path.relative_to(ROOT)))
        if not check:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(expected)
    require(not check or not stale, 'Refusing stale outputs. Rebuild '+', '.join(stale))
    print(('Verified' if check else 'Built')+' guide, article, Markdown and ZIP. Changes:',len(stale))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(required=True, dest='action')
    cmds.add_parser('build')
    cmds.add_parser('check')
    p = cmds.add_parser('prepare')
    p.add_argument('destination',type=Path)
    p.add_argument('--cases',type=Path,default=HERE/'cases.json')
    args = parser.parse_args()
    build(args.action != 'build')
    if args.action == 'prepare':
        prepare(args.destination, json.loads(args.cases.read_text('utf8')),compile_prompts(GUIDE.read_text('utf-8-sig')))


if __name__=='__main__':
    main()
