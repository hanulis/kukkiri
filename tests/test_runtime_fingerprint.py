import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging"))
from runtime_fingerprint import fingerprint


def test_the_amd_build_has_its_own_fingerprint():
    assert fingerprint(ROOT) != fingerprint(ROOT, "rocm")
    assert len(fingerprint(ROOT)) == len(fingerprint(ROOT, "rocm")) == 16


def test_the_nvidia_fingerprint_is_unchanged():
    assert fingerprint(ROOT) in {"fe989446824e12ea", "722a9495c57b8812"}



def _rocm_build():
    import importlib.util

    spec = importlib.util.spec_from_file_location("rocm_build", ROOT / "packaging" / "windows" / "rocm_build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_amd_build_script_is_build_ps1_with_amds_gpu_stack():
    out = _rocm_build().build_script()
    nvidia = (ROOT / "packaging" / "windows" / "build.ps1").read_text()
    assert "rocm10.2.0" in out and "constraints-rocm.txt" in out
    code = "\n".join(x for x in out.splitlines() if not x.lstrip().startswith("#")).lower()
    assert "tensorrt" not in code and "cu130" not in code and "pynvvideocodec" not in code
    for shared in ("# 1. Python", "# 3. ffmpeg", "# 4. launchers", "vcruntime140_threads.dll"):
        assert shared in nvidia and shared in out


def test_the_amd_pins_are_nvidias_with_amds_pytorch():
    lines = [x for x in _rocm_build().constraints().splitlines() if x and not x.startswith("#")]
    pins = dict(x.split("==", 1) for x in lines)
    assert pins["torch"] == "2.14.0+rocm10.2.0" and pins["rocm"] == "10.2.0"
    nvidia = (ROOT / "packaging" / "windows" / "constraints.txt").read_text()
    assert pins["transformers"] in nvidia and "torch==2.14.0+cu130" not in lines
    assert len(lines) == len(set(x.split("==")[0].lower() for x in lines))
