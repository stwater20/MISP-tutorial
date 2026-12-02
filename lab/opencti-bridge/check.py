#!/usr/bin/env python3
"""Read back the local OpenCTI fixture after an official Connector run."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from fixture import CASE_TITLE, NEGATIVE

WORK = '''query($id:String!){
  connector(id:$id){
    works{id status timestamp errors{message} tracking{import_expected_number import_processed_number}}
  }
}'''
REPORTS = '''query($name:String!){
  reports(search:$name,first:25){
    edges{node{
      id standard_id name objectMarking{definition} objectLabel{value}
      externalReferences(first:10){edges{node{url}}}
      objects(first:100){edges{node{
        __typename
        ... on StixCyberObservable{id observable_value}
        ... on Indicator{id pattern}
        ... on AttackPattern{id name x_mitre_id}
        ... on StixCoreRelationship{id relationship_type}
      }}}
    }}
  }
}'''


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def load_env(path):
    return dict(line.split('=', 1) for line in path.read_text().splitlines() if '=' in line and not line.startswith('#'))


def verify(args):
    origin = urlsplit(args.origin)
    if origin.scheme != 'http' or origin.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise SystemExit('Specify the loopback HTTP origin of this standalone OpenCTI lab.')
    if origin.path not in ('', '/') or origin.username is not None or origin.query or origin.fragment:
        raise SystemExit('Specify an origin without credentials, a path, or query parameters.')
    token = load_env(args.opencti_env)['OPENCTI_ADMIN_TOKEN']
    connector_id = load_env(args.bridge_env)['BRIDGE_CONNECTOR_ID']
    opener = build_opener(ProxyHandler({}), NoRedirect())
    url = f'{origin.scheme}://{origin.netloc}/graphql'

    def query(document, variables):
        request = Request(
            url, data=json.dumps({'query': document, 'variables': variables}).encode(),
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {token}'},
        )
        with opener.open(request, timeout=15) as response:
            result = json.load(response)
        if errors := result.get('errors'):
            messages = ', '.join(error['message'].replace(token, '[redacted]') for error in errors)
            raise RuntimeError('OpenCTI query failed: ' + messages)
        return result['data']

    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        connector = query(WORK, {'id': connector_id}).get('connector')
        works = connector.get('works') if connector else None
        if works:
            work = max(works, key=lambda item: item['timestamp'])
            if work['errors']:
                raise SystemExit('Connector work reported errors. Inspect the local OpenCTI work record.')
            if work['status'] == 'complete':
                tracking = work['tracking']
                if not 0 < tracking['import_expected_number'] == tracking['import_processed_number']:
                    raise SystemExit('Connector work completed without processing the expected bundles.')
                print('PASS official Connector work complete with bundles processed and no errors.')
                break
        time.sleep(3)
    else:
        raise SystemExit('The official Connector did not complete a nonempty import within 180 seconds.')

    def reports(name):
        return [edge['node'] for edge in query(REPORTS, {'name': name})['reports']['edges'] if edge['node']['name'] == name]

    matched = reports(CASE_TITLE)
    if len(matched) != 1 or reports(NEGATIVE):
        raise SystemExit('Expected one case Report and zero Reports for the level 1 distribution control.')
    report = matched[0]
    objects = [edge['node'] for edge in report['objects']['edges']]
    types = Counter(obj['__typename'] for obj in objects)
    observations = sorted({obj['observable_value'] for obj in objects if obj.get('observable_value')})
    patterns = sorted({obj['pattern'] for obj in objects if obj.get('pattern')})
    attack_patterns = sorted(
        ({'name': obj['name'], 'x_mitre_id': obj['x_mitre_id']} for obj in objects if obj['__typename'] == 'AttackPattern'),
        key=lambda item: (item['name'], item['x_mitre_id'] or ''),
    )
    relationships = dict(Counter(obj['relationship_type'] for obj in objects if obj.get('relationship_type')))
    markings = sorted(item['definition'] for item in report['objectMarking'])
    labels = sorted(item['value'] for item in report['objectLabel'])
    references = [edge['node']['url'] for edge in report['externalReferences']['edges']]
    if not {'login.example', '192.0.2.10'}.issubset(observations):
        raise SystemExit('The Report is missing the example domain or IP.')
    if not any('192.0.2.10' in pattern for pattern in patterns):
        raise SystemExit('Unexpected detection pattern mapping for the domain and IP.')
    if 'TLP:CLEAR' not in markings or 'sectools-opencti-lab' not in labels:
        raise SystemExit('The Report is missing its public TLP marking or exercise label.')
    if not any('99f6f54e-d6ce-5b2a-bea3-bdbf6fda1b87' in (reference or '') for reference in references):
        raise SystemExit('The Report is missing its original MISP Event reference.')
    print('PASS one case Report; level 1 control absent; source reference verified.')
    print('PASS domain and IP Observables; IP detection pattern present.')
    print('OBSERVED context domain Indicator:', any("domain-name:value = 'login.example'" in pattern for pattern in patterns))
    if not attack_patterns or not {'based-on', 'related-to'}.issubset(relationships):
        raise SystemExit('The Report is missing its expected pattern or relationship types.')
    print('PASS markings, labels, Attack Patterns, and relationship types read from the Report.')
    result = {
        'report_id': report['id'], 'standard_id': report['standard_id'], 'object_types': dict(types),
        'observables': observations, 'patterns': patterns, 'markings': markings, 'labels': labels,
        'attack_patterns': attack_patterns, 'relationships': relationships,
        'object_ids': sorted(obj['id'] for obj in objects if obj.get('id')),
    }
    if args.compare and result != json.loads(args.compare.read_text()):
        raise SystemExit('Replay changed the Report identity or observed object set.')
    if args.compare:
        print('PASS full replay preserved the same Report and object set.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--opencti-env', type=Path, required=True)
    parser.add_argument('--bridge-env', type=Path, default=Path(__file__).with_name('.env.bridge'))
    parser.add_argument('--origin', default='http://127.0.0.1:18080')
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--compare', type=Path)
    args = parser.parse_args()
    result = verify(args)
    if args.snapshot:
        with args.snapshot.open('x') as output:
            output.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print('RESULT ' + json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()
