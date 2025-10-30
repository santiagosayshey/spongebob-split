import subprocess
import json
from pathlib import Path

def encode_episode(amazon_file, episode, output_dir, preset=4, crf=28, debug=False, dry_run=False):
    """Encode a single episode using timestamps from metadata"""
    title = episode['title']
    episode_num = episode.get('episode_num', 1)
    season = 1

    if 'start' not in episode:
        if debug or dry_run:
            print(f"Skipping E{episode_num:02d}: {title} (no timestamp)")
        return None

    start_time = episode['start']
    next_start = episode.get('next_start')

    output_file = output_dir / f"SpongeBob.SquarePants.S{season:02d}E{episode_num:02d}.{title.replace(' ', '.')}.1080p.WEBRip.DDP2.0.AV1-PiXiES.mkv"

    if output_file.exists():
        if debug or dry_run:
            print(f"Skipping S{season:02d}E{episode_num:02d}: {title} (already exists)")
        return output_file

    if debug or dry_run:
        print(f"Encoding S{season:02d}E{episode_num:02d}: {title}")
        print(f"  Start: {start_time:.2f}s")
        if next_start:
            print(f"  End: {next_start:.2f}s")
        print(f"  Output: {output_file.name}")

    if dry_run:
        return output_file

    cmd = [
        'docker', 'run', '--rm',
        '-v', f'{Path.cwd()}:/work',
        '-w', '/work',
        'linuxserver/ffmpeg',
        '-ss', str(start_time),
    ]

    if next_start:
        cmd.extend(['-to', str(next_start)])

    cmd.extend([
        '-i', str(amazon_file),
        '-map', '0',
        '-c:v', 'libsvtav1',
        '-preset', str(preset),
        '-crf', str(crf),
        '-g', '240',
        '-svtav1-params', 'tune=0:film-grain=4:enable-qm=1:qm-min=2:enable-overlays=1:scd=1',
        '-pix_fmt', 'yuv420p10le',
        '-c:a', 'copy',
        '-c:s', 'copy',
        '-y', str(output_file)
    ])

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise Exception(f"Encoding failed: {result.stderr}")

    return output_file

def process_all(metadata_file, output_dir, preset=4, crf=28, debug=False, dry_run=False):
    """Encode all episodes from metadata"""
    output_dir = Path(output_dir)

    if not dry_run:
        output_dir.mkdir(exist_ok=True, parents=True)

    with open(metadata_file, 'r') as f:
        metadata = json.load(f)

    total_episodes = sum(1 for data in metadata['files'].values() for ep in data['episodes'] if 'start' in ep)
    current = 0

    if dry_run:
        print(f"\n=== DRY RUN - No files will be encoded ===")
        print(f"Would encode {total_episodes} episodes with preset={preset}, crf={crf}")
        print(f"Output directory: {output_dir}")

    episode_num = 1
    for amazon_file, data in metadata['files'].items():
        if debug or dry_run:
            print(f"\nProcessing {Path(amazon_file).name}")

        episodes_with_timestamps = [ep for ep in data['episodes'] if 'start' in ep]

        for i, episode in enumerate(data['episodes']):
            if 'start' not in episode:
                if debug or dry_run:
                    print(f"\nSkipping {episode['episode']}: {episode['title']} (no timestamp)")
                episode_num += 1
                continue

            current += 1
            if debug or dry_run:
                print(f"\n[{current}/{total_episodes}]")

            episode['episode_num'] = episode_num

            # Find next episode start time for end point
            next_start = None
            for j in range(i + 1, len(data['episodes'])):
                if 'start' in data['episodes'][j]:
                    next_start = data['episodes'][j]['start']
                    break

            episode['next_start'] = next_start
            encode_episode(amazon_file, episode, output_dir, preset, crf, debug, dry_run)
            episode_num += 1

    if dry_run:
        print(f"\n=== DRY RUN COMPLETE ===")
    else:
        print(f"\nEncoding complete! {total_episodes} episodes encoded to {output_dir}")
