"""Find recorded claims whose declared support no longer matches the workspace.

References within a support set are conjunctive; separate sets are alternatives.
Only observations and earlier claims can be referenced, keeping the graph acyclic.
"""
import argparse
import json
from pathlib import Path

from agent_tools.evidence import freshness


LIMITS = (
    'Matching declared inputs is not semantic validity. Dependencies, environment, '
    'oracle quality and claim-to-support links are caller supplied and incomplete. '
    'No workspace restoration, memory erasure, causal diagnosis or repair is performed.'
)


def assess(root, ledger):
    """Check input identity and propagate stale support without running commands.

    Revocation persists after restoration; ordinary staleness is reversible.
    Unreadable inputs remain unknown. Matching inputs do not establish claim truth.
    """
    if ledger.get('schema_version') != 1:
        raise ValueError('Expected support ledger schema 1')
    observations = ledger.get('observations', [])
    claims = ledger.get('claims', [])
    nodes = {}
    ids = [item.get('id') for item in observations + claims]
    if (any(not isinstance(key, str) or not key for key in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError('Node IDs must be unique nonempty strings')
    revoked = ledger.get('revoked_observation_ids', [])
    if (not isinstance(revoked, list) or len(set(revoked)) != len(revoked)
            or not set(revoked) <= {item['id'] for item in observations}):
        raise ValueError('Revocations must name distinct recorded observations')
    for observation in observations:
        key = observation['id']
        if key in revoked:
            nodes[key] = {'kind': 'observation', 'status': 'revoked'}
            continue
        record = observation['record']
        # freshness() expects the endpoint record written by evidence.observe().
        if record.get('schema_version') != 2:
            raise ValueError('Expected execution observation schema 2')
        try:
            check = freshness(root, record)
            matches = check['record_matches_declared_inputs']
            status = 'matches_declared_inputs' if matches else 'stale'
            nodes[key] = {'kind': 'observation', 'status': status,
                          'changed_files': check['changed_files'],
                          'changed_artifacts': check['changed_artifacts']}
        except (OSError, ValueError) as error:
            nodes[key] = {'kind': 'observation', 'status': 'unknown',
                          'error_type': type(error).__name__}
    for claim in claims:
        key = claim['id']
        alternatives = claim.get('support_sets', [])
        if not isinstance(claim.get('text'), str) or not claim['text'].strip():
            raise ValueError('Claims require explicit text')
        if not isinstance(alternatives, list):
            raise ValueError('support_sets must be a list of reference lists')
        assessed = []
        for references in alternatives:
            if (not isinstance(references, list) or not references
                    or any(not isinstance(ref, str) for ref in references)
                    or len(set(references)) != len(references)):
                raise ValueError('An empty or duplicate support set is not evidence')
            if any(ref not in nodes for ref in references):
                raise ValueError('References must name observations or earlier claims')
            states = [nodes[ref]['status'] for ref in references]
            if all(state == 'matches_declared_inputs' for state in states):
                status = 'matches_declared_inputs'
            elif any(state in ('stale', 'revoked', 'unsupported') for state in states):
                status = 'unsupported'
            else:
                status = 'unknown'
            assessed.append({'references': references, 'status': status})
        states = [alternative['status'] for alternative in assessed]
        if 'matches_declared_inputs' in states:
            status = 'matches_declared_inputs'
        elif 'unknown' in states:
            status = 'unknown'
        else:
            status = 'unsupported'
        nodes[key] = {'kind': 'claim', 'text': claim['text'], 'status': status,
                      'support_sets': assessed, 'semantic_verdict': 'unresolved'}
    return {
        'schema_version': 1, 'nodes': nodes,
        'claims_requiring_review': [claim['id'] for claim in claims
            if nodes[claim['id']]['status'] != 'matches_declared_inputs'],
        'semantic_verdict': 'unresolved', 'limits': LIMITS,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--ledger', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(assess(args.root, json.loads(args.ledger.read_bytes())), indent=2))


if __name__ == '__main__':
    main()
