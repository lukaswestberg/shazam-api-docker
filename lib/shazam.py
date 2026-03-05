import asyncio
import numpy as np
from scipy.signal import butter, sosfilt, resample
import scipy.io.wavfile as wav
from shazamio import Shazam, Serialize, SearchParams
from shazamio import HTTPClient
from shazamio.factory_misc import FACTORY_TRACK
from aiohttp_retry import ExponentialRetry
from shazamio.schemas.models import TrackInfo, ResponseTrack
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar, Coroutine, Any, Tuple, Union
from moviepy import VideoFileClip, AudioClip, AudioArrayClip
from moviepy.audio.fx import (
    AudioLoop,
    AudioNormalize
)
from io import BytesIO
import tempfile

T = TypeVar("T")

AUDIO_CODEC = "pcm_s16le"
AUDIO_EXTENSION = ".wav"


def bandpass(audio: AudioClip, low=300, high=5000, sr=44100, order=5) -> AudioArrayClip:
    sos = butter(order, [low, high], btype="band", fs=sr, output="sos")
    aud = sosfilt(sos, audio.to_soundarray(fps=sr), axis=0)
    return AudioArrayClip(aud, fps=sr)


def highpass(audio: AudioClip, cutoff=250, sr=44100, order=5) -> AudioArrayClip:
    sos = butter(order, cutoff, btype="high", fs=sr, output="sos")
    aud = sosfilt(sos, audio.to_soundarray(fps=sr), axis=0)
    return AudioArrayClip(aud, fps=sr)


def preprocess_audio(clip: AudioClip, sr=44100) -> AudioArrayClip:
    audio = clip.to_soundarray(fps=sr)  # resample at extraction time

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.9

    audio = audio[: sr * 15]

    clean = AudioArrayClip(audio.reshape(-1, 1), fps=sr)
    return clean


def extract_wav(clip: AudioClip, out_path: str, sr=44100) -> str:
    audio = clip.to_soundarray(fps=sr)

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.9

    audio = audio[: sr * 15]

    # convert to 16-bit PCM and write directly
    audio_16 = (audio * 32767).astype(np.int16)
    wav.write(out_path, sr, audio_16)
    return out_path


def get_shazam_client() -> Shazam:
    """
    Returns a Shazam client instance.

    :return: Shazam client
    :rtype: Shazam
    """
    client = Shazam(
        http_client=HTTPClient(
            retry_options=ExponentialRetry(
                attempts=50,
                max_timeout=60,
                statuses={500, 502, 503, 504, 429},
            ),
        )
    )

    return client

def run_coroutine_sync(coroutine: Coroutine[Any, Any, T], timeout: float = 30) -> T:
    def run_in_new_loop():
        new_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(new_loop)
        try:
            return new_loop.run_until_complete(coroutine)
        finally:
            new_loop.close()

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coroutine)

    if threading.current_thread() is threading.main_thread():
        if not loop.is_running():
            return loop.run_until_complete(coroutine)
        else:
            with ThreadPoolExecutor() as pool:
                future = pool.submit(run_in_new_loop)
                return future.result(timeout=timeout)
    else:
        return asyncio.run_coroutine_threadsafe(coroutine, loop).result()


def extract_audio_from_video(video_path: str, loop_count: int = 1) -> bytes:
    """
    Docstring for extract_audio_from_video_url

    :param video_path: Path of the video to extract audio from
    :type video_path: str
    :return: Extracted audio data
    :rtype: bytes
    """
    with VideoFileClip(video_path) as video:
        audio = video.audio

        # If loop_count is greater than 1, we can loop the audio to make it longer
        if loop_count > 1:
            audio = audio.with_effects([
                AudioLoop(n_loops=loop_count)
            ])

        # Create a temporary file to hold the audio data
        with tempfile.NamedTemporaryFile(suffix=AUDIO_EXTENSION) as temp_audio_file:
            audio.write_audiofile(
                temp_audio_file.name,
                fps=44100,
                logger=None,
                codec=AUDIO_CODEC,
            )
            temp_audio_file.seek(0)
            audio_data = temp_audio_file.read()
    return audio_data


def extract_audio_file_from_video(video_path: str, loop_count: int = 1) -> Path:
    """
    Docstring for extract_audio_from_video_url

    :param video_path: Path of the video to extract audio from
    :type video_path: str
    :return: Extracted audio file path
    :rtype: Path
    """
    with VideoFileClip(video_path) as video:
        audio = video.audio

        # audio = bandpass(audio, low=300, high=5000, sr=44100)
        # audio = highpass(audio, cutoff=200, sr=44100)

        # audio = audio.with_effects([
        #     AudioNormalize(),
        #     AudioLoop(duration=15)
        # ])

        # audio = preprocess_audio(audio, sr=44100)

        # Create a temporary file to hold the audio data
        with tempfile.NamedTemporaryFile(suffix=AUDIO_EXTENSION, delete=False) as temp_audio_file:
            audio.write_audiofile(
                temp_audio_file.name,
                fps=44100,
                logger=None,
                codec=AUDIO_CODEC,
            )
            # extract_wav(audio, temp_audio_file.name, sr=44100)
            return Path(temp_audio_file.name).resolve()


async def _get_music_info(track_id) -> Tuple[dict, TrackInfo]:
    shazam = get_shazam_client()
    about_track = await shazam.track_about(track_id=track_id)
    serialized = Serialize.track(data=about_track)

    return about_track, serialized


async def _recognize_music(music_data: Union[bytes, str, Path]) -> ResponseTrack:
    shazam = get_shazam_client()
    
    options = SearchParams(
        segment_duration_seconds=25,
    )
    
    result = await shazam.recognize(data=music_data, options=options)

    result = FACTORY_TRACK.load(result, ResponseTrack)

    return result

def recognize_music(music_data: Union[bytes, str, Path]) -> ResponseTrack:
    if isinstance(music_data, Path):
        music_data = str(music_data)
        
    return run_coroutine_sync(_recognize_music(music_data))

def get_music_info(track_id):
    return run_coroutine_sync(_get_music_info(track_id))
