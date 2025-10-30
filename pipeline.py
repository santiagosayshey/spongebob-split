#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from src.parser import load_files, map_dvd_to_amazon
from src.correlator import process_all
from src.encoder import process_all as encode_all

METADATA_FILE = 'metadata.json'

def main():
    parser = argparse.ArgumentParser(description='SpongeBob encoding pipeline')
    parser.add_argument('--debug', action='store_true', help='Enable debug output')
    parser.add_argument('--max', type=int, help='Maximum number of Amazon files to process')
    parser.add_argument('--encode', action='store_true', help='Run encoding after correlation')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be encoded without actually encoding')
    parser.add_argument('--preset', type=int, default=4, help='SVT-AV1 preset (default: 4)')
    parser.add_argument('--crf', type=int, default=28, help='CRF value (default: 28)')
    parser.add_argument('--output', type=str, default='output', help='Output directory (default: output)')
    args = parser.parse_args()

    if not Path(METADATA_FILE).exists():
        metadata = {'files': {}}
        with open(METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)

    dvd_episodes, amazon_files = load_files(debug=args.debug)

    if args.debug:
        print(f"\nFound {len(dvd_episodes)} DVD episodes")
        print(f"Found {len(amazon_files)} Amazon files")
        print("\n=== Mapping ===")

    mapping = map_dvd_to_amazon(dvd_episodes, amazon_files, metadata_file=METADATA_FILE, debug=args.debug)

    if args.debug:
        print(f"\nMapped {len(mapping)} Amazon files to DVD episodes")
        if args.max:
            print(f"Processing first {args.max} file(s)")
        print("\n=== Running Correlation ===")

    process_all(mapping, metadata_file=METADATA_FILE, debug=args.debug, max_files=args.max)

    print(f"\nMetadata saved to {METADATA_FILE}")

    if args.encode or args.dry_run:
        if args.debug or args.dry_run:
            print(f"\n=== Encoding Episodes ===")
            print(f"Preset: {args.preset}, CRF: {args.crf}")

        encode_all(METADATA_FILE, args.output, preset=args.preset, crf=args.crf, debug=args.debug, dry_run=args.dry_run)

if __name__ == '__main__':
    main()
