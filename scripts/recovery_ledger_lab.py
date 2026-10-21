"""Constructed corruption/restoration case for support bookkeeping, not repair efficacy."""
import json
from pathlib import Path
import sys
import tempfile

from agent_tools.evidence import observe
from agent_tools.support_ledger import assess


def demonstrate():
    with tempfile.TemporaryDirectory(prefix='gemma-ledger-lab-') as directory:
        root = Path(directory)
        source = root / 'module.py'
        clean = b'def increment(x):\n    return x + 1\n'
        source.write_bytes(clean)
        contract = root / 'contract.txt'
        contract.write_text('For integer x, increment(x) returns x+1.\n', encoding='utf-8')
        # Use compile(), not py_compile, to avoid side effects from a bytecode file.
        command = [sys.executable, '-c',
                   "compile(open('module.py', 'rb').read(), 'module.py', 'exec')"]
        before = observe(root, ['module.py'], command, repeats=1)
        issue = observe(root, ['contract.txt'], [sys.executable, '-c', 'pass'], repeats=1)
        source.write_bytes(b'def increment(x):\n    return x + (\n')
        broken = observe(root, ['module.py'], command, repeats=1)
        ledger = {'schema_version': 1, 'observations': [
            {'id': 'clean_compile', 'record': before},
            {'id': 'declared_contract', 'record': issue},
            {'id': 'broken_compile', 'record': broken}], 'claims': [
            {'id': 'syntax_problem', 'text': 'The inspected module currently fails compilation.',
             'support_sets': [['broken_compile']]},
            {'id': 'next_action', 'text': 'Investigate the recorded compilation error next.',
             'support_sets': [['syntax_problem']]},
            {'id': 'contract', 'text': 'The declared increment obligation remains available.',
             'support_sets': [['declared_contract']]},
        ]}
        damaged = assess(root, ledger)
        source.write_bytes(clean)
        restored = assess(root, ledger)
        assert before['runs'][0]['exit_code'] == 0
        assert broken['runs'][0]['exit_code'] != 0
        assert damaged['claims_requiring_review'] == []
        assert restored['claims_requiring_review'] == ['syntax_problem', 'next_action']
        assert restored['nodes']['contract']['status'] == 'matches_declared_inputs'
        return {
            'scope': 'constructed_CPU_bookkeeping_example_not_Gemma_or_benchmark_evaluation',
            'before_exit_code': before['runs'][0]['exit_code'],
            'damaged_exit_code': broken['runs'][0]['exit_code'],
            'source_restored_byte_for_byte': source.read_bytes() == clean,
            'damaged_assessment': damaged, 'restored_assessment': restored,
            'limits': [
                'Corruption is deliberately injected; this does not estimate natural frequency.',
                'Claim text and support edges are hand-declared, not automatically discovered.',
                'The contract file is a fixture; hashing it does not prove an API contract.',
                'No model acts, no repair improvement is measured, no memory is actually erased.',
            ],
        }


if __name__ == '__main__':
    print(json.dumps(demonstrate(), indent=2))
