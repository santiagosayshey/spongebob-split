import subprocess
import numpy as np
from pathlib import Path
from scipy import signal
import tempfile
import json
import os

def extract_audio(video_path, duration=None, sample_rate=16000):
    """Extract audio from video file as mono WAV at specified sample rate"""
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        tmp_path = tmp.name

    try:
        cmd = [
            'ffmpeg', '-i', str(video_path),
            '-vn',
            '-ac', '1',
            '-ar', str(sample_rate),
            '-f', 'wav'
        ]

        if duration:
            cmd.extend(['-t', str(duration)])

        cmd.extend(['-y', tmp_path])

        subprocess.run(cmd, check=True, capture_output=True)

        with open(tmp_path, 'rb') as f:
            f.seek(44)
            audio_data = np.frombuffer(f.read(), dtype=np.int16)

        return audio_data.astype(np.float32)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

def find_offset(reference_audio, search_audio, sample_rate=16000):
    """Find the offset where reference_audio appears in search_audio"""
    reference_audio = reference_audio / np.max(np.abs(reference_audio))
    search_audio = search_audio / np.max(np.abs(search_audio))

    correlation = signal.correlate(search_audio, reference_audio, mode='valid')
    peak_idx = np.argmax(np.abs(correlation))
    confidence = np.abs(correlation[peak_idx]) / len(reference_audio)
    offset_seconds = peak_idx / sample_rate

    return offset_seconds, confidence

def correlate_episodes(amazon_file, dvd_episodes, debug=False, dvd_duration=60):
    """Find timestamps for each DVD episode in the Amazon file"""
    timestamps = []

    work_dir = Path('work')
    work_dir.mkdir(exist_ok=True)

    if debug:
        print(f"\nProcessing {amazon_file.name}")
        print("  Extracting Amazon audio...")

    amazon_audio = extract_audio(amazon_file)

    for dvd_ep in dvd_episodes:
        if debug:
            print(f"  Correlating {dvd_ep.path.name} (using first {dvd_duration}s)...")

        dvd_audio = extract_audio(dvd_ep.path, duration=dvd_duration)
        offset, confidence = find_offset(dvd_audio, amazon_audio)

        timestamps.append({
            'episode': f'S{dvd_ep.season:02d}E{dvd_ep.episode:02d}{dvd_ep.segment}',
            'title': dvd_ep.title,
            'start': offset
        })

        if debug:
            print(f"    Start: {offset:.2f}s")

    return timestamps

def process_all(mapping, metadata_file, debug=False, max_files=None, dvd_duration=60):
    """Process all Amazon files and update metadata with timestamps"""
    with open(metadata_file, 'r') as f:
        metadata = json.load(f)

    count = 0
    for amazon_file, dvd_episodes in mapping.items():
        if max_files and count >= max_files:
            break

        file_key = str(amazon_file)
        episodes = metadata['files'][file_key]['episodes']

        all_have_timestamps = all('start' in ep for ep in episodes)
        if all_have_timestamps:
            if debug:
                print(f"\nSkipping {amazon_file.name} (all episodes already have timestamps)")
            count += 1
            continue

        timestamps = correlate_episodes(amazon_file, dvd_episodes, debug, dvd_duration)

        for i, ts in enumerate(timestamps):
            metadata['files'][file_key]['episodes'][i]['start'] = ts['start']

        count += 1

    with open(metadata_file, 'w') as f:
        json.dump(metadata, f, indent=2)
