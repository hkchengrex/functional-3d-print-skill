"""Flatten Bambu Studio system presets into complete profiles for the CLI. Standard library only.

Follows each preset's `inherits` chain and merges the `include` templates, which hold the
start, end and filament-change G-code. Writes machine.json, process.json and filament_<n>.json.
"""
import argparse
import json
from pathlib import Path
import sys

DEFAULT_PROFILES = 'C:/Program Files/Bambu Studio/resources/profiles/BBL'
META = ('name', 'inherits', 'include', 'instantiation', 'type', 'from')
ID_KEY = {'machine': 'printer_settings_id', 'process': 'print_settings_id', 'filament': 'filament_settings_id'}


def load(profiles, kind, name):
    path = profiles / kind / f'{name}.json'
    if not path.exists():
        raise FileNotFoundError(f'No {kind} preset named {name!r} in {profiles / kind}')
    return json.loads(path.read_text(encoding='utf-8-sig'))


def flatten(profiles, kind, name):
    """Parent chain first, then included templates, then the preset's own keys."""
    data = load(profiles, kind, name)
    merged = flatten(profiles, kind, data['inherits']) if data.get('inherits') else {}
    for template in data.get('include', []):
        merged.update(flatten(profiles, kind, template))
    merged.update({k: v for k, v in data.items() if k not in META})
    return merged


def resolve(profiles, kind, name):
    data = flatten(profiles, kind, name)
    data.update(name=name, type=kind, instantiation='true')
    data['from'] = 'system'
    data[ID_KEY[kind]] = [name] if kind == 'filament' else name
    return data


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--machine', required=True, help='system printer preset name')
    p.add_argument('--process', required=True, help='system process preset name')
    p.add_argument('--filament', action='append', required=True, help='system filament preset name; repeat per slot')
    p.add_argument('--colour', action='append', default=[], help='#RRGGBB per filament slot, in slot order')
    p.add_argument('--bed-type', help='curr_bed_type, exactly as the slicer names the plate')
    p.add_argument('--out', required=True, help='output directory')
    p.add_argument('--profiles', default=DEFAULT_PROFILES, help='vendor profile directory of the installed slicer')
    a = p.parse_args(argv)
    profiles, out = Path(a.profiles), Path(a.out)
    assert len(a.colour) <= len(a.filament), 'More colours than filaments'
    out.mkdir(parents=True, exist_ok=True)
    written, warnings = {}, []

    def save(filename, data):
        (out / filename).write_text(json.dumps(data, indent=2), encoding='utf-8')
        return str(out / filename)

    machine = resolve(profiles, 'machine', a.machine)
    if len(machine.get('machine_start_gcode', '')) < 200:
        warnings.append('machine_start_gcode is missing or very short; check the preset include templates')
    written['machine'] = save('machine.json', machine)
    process = resolve(profiles, 'process', a.process)
    if a.bed_type:
        process['curr_bed_type'] = a.bed_type
    else:
        warnings.append('No --bed-type: the slice uses the slicer default plate and its bed temperature')
    written['process'] = save('process.json', process)
    written['filaments'] = []
    for slot, name in enumerate(a.filament, 1):
        filament = resolve(profiles, 'filament', name)
        if slot <= len(a.colour):
            filament['filament_colour'] = [a.colour[slot - 1]]
        written['filaments'].append(save(f'filament_{slot}.json', filament))
    print(json.dumps({'status': 'ok', **written, 'bed_type': process.get('curr_bed_type'),
                      'start_gcode_chars': len(machine.get('machine_start_gcode', '')), 'warnings': warnings}))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'status': 'error', 'error': str(exc)}))
        sys.exit(1)
