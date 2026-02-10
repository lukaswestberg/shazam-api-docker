import asyncio
from shazamio import Shazam, Serialize
from shazamio.schemas.models import TrackInfo
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import TypeVar, Coroutine, Any, Tuple
from moviepy import VideoFileClip
from io import BytesIO
import tempfile

T = TypeVar("T")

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


def extract_audio_from_video(video_path: str) -> bytes:
    """
    Docstring for extract_audio_from_video_url

    :param video_path: Path of the video to extract audio from
    :type video_path: str
    :return: Extracted audio data
    :rtype: bytes
    """
    with VideoFileClip(video_path) as video:
        audio = video.audio
        # Create a temporary file to hold the audio data
        with tempfile.NamedTemporaryFile(suffix=".mp3") as temp_audio_file:
            audio.write_audiofile(temp_audio_file.name, codec="mp3", logger=None)
            temp_audio_file.seek(0)
            audio_data = temp_audio_file.read()
    return audio_data


async def _get_music_info(track_id) -> Tuple[dict, TrackInfo]:
    shazam = Shazam()
    about_track = await shazam.track_about(track_id=track_id)
    serialized = Serialize.track(data=about_track)

    return about_track, serialized


async def _recognize_music(music_data: bytes) -> dict:
    shazam = Shazam()
    recognized_track = await shazam.recognize(data=music_data)
    return recognized_track


def recognize_music(music_data: bytes) -> Tuple[dict, TrackInfo]:
    return run_coroutine_sync(_recognize_music(music_data))


def get_music_info(track_id):
    return run_coroutine_sync(_get_music_info(track_id))
