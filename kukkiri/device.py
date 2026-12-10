from __future__ import annotations

import contextlib
import logging
import os
import re
import sys
import threading
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import torch


class Device(str, Enum):
    CUDA = "cuda"
    MPS = "mps"
    CPU = "cpu"


def env_problem() -> str | None:
    env = os.environ.get("KUKKIRI_DEVICE")
    if env and env not in [d.value for d in Device]:
        return f"KUKKIRI_DEVICE is {env}: it must be one of {', '.join(d.value for d in Device)}, or unset"
    return None


def pick() -> Device:
    env = os.environ.get("KUKKIRI_DEVICE")
    if env:
        return Device(env)
    import torch

    if not torch.cuda.is_available() and torch.backends.mps.is_available():
        return Device.MPS
    return Device.CUDA


def rocm() -> bool:
    if pick() is not Device.CUDA:
        return False
    if os.environ.get("KUKKIRI_ROCM") == "1":
        return True
    import torch

    return torch.version.hip is not None


def nvidia() -> bool:
    return pick() is Device.CUDA and not rocm()


_nv_video: bool | None = None


def nv_video() -> bool:
    global _nv_video
    if _nv_video is None:
        _nv_video = nvidia() and _nv_video_libs()
        if not _nv_video and nvidia():
            import torch

            if torch.cuda.is_available():
                logging.getLogger(__name__).warning(
                    "NVIDIA's video decoder/encoder libraries (nvcuvid, nvidia-encode) are not available here, as in a "
                    "container without the driver's video capability: video is read and written by ffmpeg on the CPU "
                    "(slower)")
    return _nv_video


def _nv_video_libs() -> bool:
    import ctypes

    names = ("nvcuvid.dll", "nvEncodeAPI64.dll") if sys.platform == "win32" else ("libnvcuvid.so.1", "libnvidia-encode.so.1")
    try:
        for name in names:
            ctypes.CDLL(name)
    except OSError:
        return False
    return True


def half_broken() -> bool:
    env = os.environ.get("KUKKIRI_FP32")
    if env:
        return env == "1"
    if not nvidia():
        return False
    import torch

    if not torch.cuda.is_available() or torch.cuda.get_device_capability() != (7, 5):
        return False
    return not re.search(r"RTX|TITAN|\bT4\b", torch.cuda.get_device_name())


_lock = threading.RLock()


def gpu_lock():
    return contextlib.nullcontext() if pick() is Device.CUDA else _lock


def cuda_stream(**kw):
    import torch

    on = pick() is Device.CUDA and torch.cuda.is_available()
    return torch.cuda.stream(torch.cuda.Stream(**kw)) if on else contextlib.nullcontext()


def on_stream(stream):
    import torch

    return torch.cuda.stream(stream) if stream is not None else contextlib.nullcontext()


def cuda_record(t: torch.Tensor) -> None:
    if t.is_cuda:
        import torch

        t.record_stream(torch.cuda.current_stream())
