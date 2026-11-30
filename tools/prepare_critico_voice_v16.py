"""Prepare a V16 voice cache from the original Marco Romeo voice artifact."""
import argparse
import hashlib
import json
import math
import subprocess
import tempfile
import unicodedata
import zipfile
from pathlib import Path


def letters(text):
    return ''.join(char for char in unicodedata.normalize('NFKD', text).casefold()
                   if char.isalnum())


def aligned_beats(paragraphs, alignment):
    characters = alignment['characters']
    starts = alignment['character_start_times_seconds']
    if any(type(start) not in (float, int) or not math.isfinite(start) or start < 0
           for start in starts) or any(a > b for a, b in zip(starts, starts[1:])):
        raise ValueError('Tempi originali fuori ordine o non validi')
    indexed = [(letter, start) for char, start in zip(characters, starts, strict=True)
               for letter in letters(char)]
    spoken = ''.join(letter for letter, _ in indexed)
    cursor = 0
    beats = []
    for paragraph in paragraphs:
        expected = letters(paragraph)
        if not expected:
            raise ValueError('Paragrafo del copione vuoto')
        position = spoken.index(expected, cursor)
        beats.append({'text': paragraph, 'start_seconds': indexed[position][1]})
        cursor = position + len(expected)
    if not beats or any(a['start_seconds'] >= b['start_seconds'] for a, b in zip(beats, beats[1:])):
        raise ValueError('Tempi delle scene mancanti o sovrapposti')
    return beats


def prepare(archive, audio_name, output):
    if output.exists():
        raise FileExistsError(output)
    with zipfile.ZipFile(archive) as source:
        report = json.loads(source.read('VOICE_REPORT.json'))
        audio = source.read(audio_name)
        if ('Marco Romeo' not in report.get('voice', '') or report.get('single_post') is not True
                or hashlib.sha256(audio).hexdigest() != report.get('audio_sha256')):
            raise ValueError('Provenienza o checksum della voce originale discordante')
        paragraphs = source.read('SPOKEN_SCRIPT.txt').decode().strip().split('\n\n')
        beats = aligned_beats(paragraphs, json.loads(source.read('ALIGNMENT.json')))
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        cache = Path(scratch) / 'cache'
        cache.mkdir()
        wav = cache / 'VOCE.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-i', 'pipe:0', str(wav)], input=audio, check=True)
        manifest = {
            'schema': 'critico-voice-v16',
            'voice': 'ElevenLabs Marco Romeo',
            'source_audio_sha256': report['audio_sha256'],
            'wav_sha256': hashlib.sha256(wav.read_bytes()).hexdigest(),
            'beats': beats,
        }
        (cache / 'CRITICO_VOICE_V16.json').write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        cache.rename(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('audio_member', help='Exact name of the original audio inside the ZIP')
    parser.add_argument('output', type=Path, help='New directory to use as voice_cache_dir')
    args = parser.parse_args()
    prepare(args.archive, args.audio_member, args.output)
