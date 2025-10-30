import re
from pathlib import Path
from dataclasses import dataclass

@dataclass
class DVDEpisode:
    season: int
    episode: int
    segment: str
    title: str
    path: Path

@dataclass
class AmazonFile:
    season: int
    episode_range: tuple[int, int]
    titles: list[str]
    path: Path

def parse_dvd_filename(filename: str) -> DVDEpisode | None:
    match = re.match(r'SpongeBob\.SquarePants\.S(\d+)E(\d+)([a-z])\.(.+?)\.DVDRip', filename)
    if not match:
        return None
    return DVDEpisode(
        season=int(match.group(1)),
        episode=int(match.group(2)),
        segment=match.group(3),
        title=match.group(4).replace('.', ' '),
        path=Path('input/dvd') / filename
    )

def parse_amazon_filename(filename: str) -> AmazonFile | None:
    match = re.match(r'SpongeBob\.SquarePants\.S(\d+)E(\d+)-?E(\d+)\.(.+?)\.1080p\.AMZN', filename)
    if not match:
        return None
    titles = match.group(4).replace('.', ' ').split('-')
    return AmazonFile(
        season=int(match.group(1)),
        episode_range=(int(match.group(2)), int(match.group(3))),
        titles=titles,
        path=Path('input/amazon') / filename
    )

def load_files(debug=False):
    dvd_dir = Path('input/dvd')
    amazon_dir = Path('input/amazon')

    dvd_episodes = []
    for file in sorted(dvd_dir.glob('*.mkv')):
        ep = parse_dvd_filename(file.name)
        if ep:
            dvd_episodes.append(ep)
            if debug:
                print(f"DVD: S{ep.season:02d}E{ep.episode:02d}{ep.segment} - {ep.title}")

    amazon_files = []
    for file in sorted(amazon_dir.glob('*.mkv')):
        amz = parse_amazon_filename(file.name)
        if amz:
            amazon_files.append(amz)
            if debug:
                print(f"Amazon: S{amz.season:02d}E{amz.episode_range[0]:02d}-E{amz.episode_range[1]:02d} - {amz.titles}")

    return dvd_episodes, amazon_files

def map_dvd_to_amazon(dvd_episodes, amazon_files, metadata_file, debug=False):
    import json

    mapping = {}
    dvd_by_season = {}

    for dvd in dvd_episodes:
        if dvd.season not in dvd_by_season:
            dvd_by_season[dvd.season] = []
        dvd_by_season[dvd.season].append(dvd)

    with open(metadata_file, 'r') as f:
        metadata = json.load(f)

    for amz in amazon_files:
        season_dvds = dvd_by_season.get(amz.season, [])
        start_idx = amz.episode_range[0] - 1
        end_idx = amz.episode_range[1]

        amz_eps = season_dvds[start_idx:end_idx]

        if amz_eps:
            mapping[amz.path] = amz_eps

            file_key = str(amz.path)
            existing_episodes = metadata['files'].get(file_key, {}).get('episodes', [])

            new_episodes = []
            for i, ep in enumerate(amz_eps):
                episode_data = {
                    'episode': f'S{ep.season:02d}E{ep.episode:02d}{ep.segment}',
                    'title': ep.title
                }
                if i < len(existing_episodes) and 'start' in existing_episodes[i]:
                    episode_data['start'] = existing_episodes[i]['start']
                new_episodes.append(episode_data)

            metadata['files'][file_key] = {'episodes': new_episodes}

            if debug:
                print(f"\n{amz.path.name}:")
                for i, ep in enumerate(amz_eps, start=amz.episode_range[0]):
                    print(f"  Amazon E{i:02d} -> DVD S{ep.season:02d}E{ep.episode:02d}{ep.segment}: {ep.title}")

    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)

    return mapping
