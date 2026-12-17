"""Render GitHub profile SVGs. Only public repository information is published."""
from pathlib import Path
from html import escape
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from urllib.error import HTTPError, URLError
import argparse
import json
import os
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
USER = 'jackkyboy'
ASSETS = ROOT / 'assets'
GROUPS = (
    ('commitContributionsByRepository', 'totalRepositoriesWithContributedCommits'),
    ('issueContributionsByRepository', 'totalRepositoriesWithContributedIssues'),
    ('pullRequestContributionsByRepository', 'totalRepositoriesWithContributedPullRequests'),
    ('pullRequestReviewContributionsByRepository', 'totalRepositoriesWithContributedPullRequestReviews'),
)

def get_json(path, payload=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'juno-public-profile'}
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    data = None
    if payload is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(payload).encode()
    req = urllib.request.Request('https://api.github.com' + path, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=8) as response:
        if response.status != 200:
            return None
        return json.load(response)


def public_activity():
    """Rolling year; four contribution types, public repositories only."""
    if not os.environ.get('GITHUB_TOKEN'):
        return {}
    fields = ' '.join(f'{group}(maxRepositories:100) {{ repository {{ visibility }} contributions(first:1) {{ totalCount }} }} {total}' for group,total in GROUPS)
    result = get_json('/graphql', {'query': 'query($login:String!){user(login:$login){contributionsCollection{' + fields + '}}}', 'variables': {'login': USER}})
    if not isinstance(result, dict) or result.get('errors'):
        raise ValueError('GraphQL contribution query unavailable')
    collection = result['data']['user']['contributionsCollection']
    counts = []
    for group, total in GROUPS:
        rows = collection[group]
        if len(rows) != collection[total]:
            counts.append(None)  # do not present a truncated total as complete
        else:
            counts.append(sum(r['contributions']['totalCount'] for r in rows if r['repository']['visibility'] == 'PUBLIC'))
    return {'commits': counts[0], 'activity': sum(counts) if all(c is not None for c in counts) else None}


def contributor_lines(repo):
    """Lifetime additions/deletions from default-branch contributor statistics."""
    name = quote(repo['name'], safe='')
    try:
        data = get_json(f'/repos/{USER}/{name}/stats/contributors')
        if not isinstance(data, list):
            return None
        if not data:  # no usable statistics
            return None
        for contributor in data:
            if (contributor.get('author') or {}).get('login', '').casefold() == USER.casefold():
                weeks = contributor['weeks']
                added = sum(w['a'] for w in weeks)
                deleted = sum(w['d'] for w in weeks)
                # GitHub can report zero line changes for large repositories.
                if contributor['total'] > 0 and added == deleted == 0:
                    return None
                return added, deleted
        return None  # missing author may reflect an incomplete contributor list
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError):
        return None


def collect(lines=False):
    user = get_json('/users/' + USER)
    repos = []
    for page in range(1, 101):
        batch = get_json(f'/users/{USER}/repos?type=owner&per_page=100&page={page}')
        if not isinstance(batch, list):
            raise ValueError('Unexpected repository response')
        repos.extend(r for r in batch if r.get('private') is False and r.get('visibility', 'public') == 'public')
        if len(batch) < 100:
            break
    else:
        raise ValueError('Repository pagination limit reached')
    stats = {'repos': len(repos), 'stars': sum(r['stargazers_count'] for r in repos), 'followers': int(user['followers'])}
    try:
        stats.update(public_activity())
    except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        print(f'Public contribution counts unavailable ({type(exc).__name__})', file=sys.stderr)
    if lines:
        eligible = [r for r in repos if not r.get('fork') and r.get('size', 0) > 0]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(contributor_lines, eligible))
        valid = [r for r in results if r is not None]
        stats['line_coverage'] = [len(valid), len(eligible)]
        if valid:
            stats['added'] = sum(r[0] for r in valid)
            stats['deleted'] = sum(r[1] for r in valid)
    return stats


def render(theme, portrait, stats):
    dark = theme == 'dark'
    bg, fg, muted, accent, border = ('#0d1117','#e6edf3','#a0a9b6','#92a8ff','#30363d') if dark else ('#f7f7f4','#24262e','#555d6a','#3157d0','#d8d9dc')
    # Keep the original positive, white-on-dark artwork in both themes.
    # A dark inset in light mode preserves the eyes, highlights and silhouette.
    ink = '#f5f5f0'
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="510" viewBox="0 0 1000 510" role="img" aria-labelledby="title desc">',
             '<title id="title">Juno / jackkyboy</title><desc id="desc">Cat portrait, engineering and research interests, public GitHub statistics.</desc>',
             f'<rect x="1" y="1" width="998" height="508" rx="14" fill="{bg}" stroke="{border}"/>',
             f'<rect x="18" y="18" width="340" height="474" rx="9" fill="{"#0d1117" if dark else "#11151b"}"/>',
             '<g transform="translate(25 73) scale(1.12)" fill="none" stroke-width="1.03" stroke-linecap="butt">']
    for i,p in enumerate(portrait['paths'],1):
        parts.append(f'<path stroke="{ink}" stroke-opacity="{(i/len(portrait["paths"]))**0.76:.3f}" d="{escape(p, quote=True)}"/>')
    parts.append('</g>')
    parts.append(f'<g font-family="monospace" font-size="15" fill="{fg}">')
    def txt(x,y,s,color=fg,size=15,weight='normal',anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def row(y,key,val):
        txt(378,y,key,accent); txt(525,y,val)
    def rule(y,label):
        txt(378,y,label,muted,13,'bold')
        x=378+len(label)*8+14
        parts.append(f'<path d="M{x} {y-4}H974" stroke="{border}"/>')
    def v(k):
        value=(stats or {}).get(k)
        return f'{value:,}' if isinstance(value,int) and not isinstance(value,bool) and value>=0 else 'n/a'
    def metric(y,x,key,val,end):
        txt(x,y,key,accent,13); txt(end,y,val,fg,15,'bold','end')
    txt(41,43,'IDENTITY / 01','#a0a9b6',11,'bold')
    txt(41,448,'JACKKYBOY','#e6edf3',13,'bold')
    txt(41,469,'Leave signals, not noise.','#a0a9b6',11)
    txt(378,42,'juno@ashford',fg,24,'bold'); txt(378,63,'Independent engineering / research',muted,13)
    rule(86,'SYSTEM / ENGINEERING')
    row(108,'OS / IDE','macOS / VS Code')
    row(130,'Host','Ashford Works')
    row(152,'Languages','Python / TypeScript / JavaScript / Solidity / SQL')
    row(174,'Stack','Node.js / Next.js / React')
    rule(202,'RESEARCH')
    row(224,'Focus','ML / mathematical optimization / systems')
    row(246,'Exploring','Quantum computing / computational modeling')
    row(268,'Security','Smart contract security')
    rule(296,'GITHUB / PUBLIC')
    metric(319,378,'Repositories',v('repos'),620); metric(319,655,'Stars earned',v('stars'),974)
    metric(342,378,'Followers',v('followers'),620); metric(342,655,'Commits / 1y',v('commits'),974)
    metric(365,378,'Activity / 1y',v('activity'),620)
    cov=(stats or {}).get('line_coverage')
    if isinstance(cov,list) and len(cov)==2:
        txt(655,365,f'Line stats coverage: {cov[0]}/{cov[1]}',muted,12)
    metric(388,378,'Lines added',v('added'),620); metric(388,655,'Lines deleted',v('deleted'),974)
    txt(378,406,'Activity: commits, issues, PRs, reviews | Lines: owned non-fork repos',muted,11)
    rule(429,'CONNECT')
    txt(378,450,'ashford-work.com',accent,13); txt(655,450,'ORCID 0009-0003-1523-5355',fg,13)
    txt(378,476,'Drawn to systems, leaving only signals.',muted,13)
    txt(378,495,'Built in silence, understood through traces.',muted,13)
    parts.append('</g></svg>')
    return '\n'.join(parts)+'\n'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--offline',action='store_true',help='Use existing cache without network calls')
    parser.add_argument('--lines',action='store_true',help='Request public contributor line statistics')
    args=parser.parse_args()
    portrait=json.loads((ASSETS/'portrait.json').read_text())
    cache=ASSETS/'public-stats.json'
    stats=json.loads(cache.read_text()) if cache.exists() else None
    if not args.offline:
        stats=collect(lines=args.lines)
    outputs={theme:render(theme,portrait,stats) for theme in ('dark','light')}
    for theme,svg in outputs.items():
        (ASSETS/f'profile-{theme}.svg').write_text(svg)
    if stats is not None and not args.offline:
        cache.write_text(json.dumps(stats,indent=2)+'\n')

if __name__=='__main__': main()
