#!/usr/bin/env python3
"""Probe GPU acceleration capabilities available on this Linux machine."""

import ctypes.util
import grp
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile


def run_command(command, timeout=15):
    """Run a diagnostic command and return (success, output)."""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as error:
        return False, str(error)

    output = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
    return result.returncode == 0, output


def print_status(label, available, detail=""):
    status = "AVAILABLE" if available else "NOT AVAILABLE"
    suffix = f": {detail}" if detail else ""
    print(f"{label}: {status}{suffix}")


def check_dri_access():
    dri = Path("/dev/dri")
    devices = sorted(dri.glob("*")) if dri.is_dir() else []

    if not devices:
        print_status("Direct DRI access", False, "no /dev/dri devices found")
        return

    print("Direct DRI access:")
    try:
        video_group = grp.getgrnam("video").gr_gid
        render_group = grp.getgrnam("render").gr_gid
    except KeyError:
        video_group = render_group = None

    for device in devices:
        device_stat = device.stat()
        readable = os.access(device, os.R_OK)
        writable = os.access(device, os.W_OK)
        char_device = stat.S_ISCHR(device_stat.st_mode)
        group_name = "video" if device_stat.st_gid == video_group else (
            "render" if device_stat.st_gid == render_group else str(device_stat.st_gid)
        )
        mode = oct(device_stat.st_mode & 0o777)

        opened = False
        open_error = ""
        if char_device:
            try:
                descriptor = os.open(device, os.O_RDWR)
                os.close(descriptor)
                opened = True
            except OSError as error:
                open_error = str(error)

            details = f"read={'yes' if readable else 'no'}, write={'yes' if writable else 'no'}, open={'yes' if opened else 'no'}, mode={mode}, group={group_name}"
        else:
            details = f"mode={mode}, group={group_name}"
        if open_error:
            details += f", error={open_error}"
        print_status(f"  {device}", opened if char_device else readable and writable, details)


def check_vulkan():
    tool = shutil.which("vulkaninfo")
    if not tool:
        print_status("Vulkan", False, "vulkaninfo is not installed")
        return

    success, output = run_command([tool, "--summary"])
    if not success:
        print_status("Vulkan", False, "vulkaninfo could not initialize a device")
        return

    device_lines = [
        line.strip()
        for line in output.splitlines()
        if "deviceName" in line or "apiVersion" in line
    ]
    detail = "; ".join(device_lines[:4]) if device_lines else "device initialized"
    print_status("Vulkan", True, detail)


def check_opencl():
    library = ctypes.util.find_library("OpenCL")
    tool = shutil.which("clinfo")

    if not library:
        print_status("OpenCL", False, "no OpenCL shared library found")
        return

    try:
        opencl_library = ctypes.CDLL(library)
        opencl_library.clGetPlatformIDs
        runtime_loaded = True
    except (OSError, AttributeError):
        runtime_loaded = False

    if not runtime_loaded:
        print_status("OpenCL", False, f"library {library} found but could not load clGetPlatformIDs")
        return

    if tool:
        success, output = run_command([tool])
        if success:
            platforms = [line.strip() for line in output.splitlines() if line.strip().startswith("Platform Name")]
            detail = "; ".join(platforms[:4]) if platforms else "runtime loaded"
            print_status("OpenCL", True, detail)
            return

    print_status("OpenCL", True, f"runtime library: {library}; clinfo verification unavailable")


def check_vaapi():
    tool = shutil.which("vainfo")
    if not tool:
        print_status("VA-API", False, "vainfo is not installed")
        return

    success, output = run_command([tool])
    if not success:
        print_status("VA-API", False, "vainfo could not initialize a VA-API device")
        return

    profile_lines = [line.strip() for line in output.splitlines() if "VAProfile" in line]
    detail = f"{len(profile_lines)} profile(s) reported" if profile_lines else "device initialized"
    print_status("VA-API", True, detail)


def check_ffmpeg_acceleration():
    tool = shutil.which("ffmpeg")
    if not tool:
        print_status("FFmpeg GPU access", False, "ffmpeg is not installed")
        return

    methods = []
    success, hw_output = run_command([tool, "-hide_banner", "-hwaccels"])
    if success:
        methods = [line.strip() for line in hw_output.splitlines() if line.strip() and not line.startswith("Hardware acceleration")]
        print_status("FFmpeg hardware decoding", bool(methods), ", ".join(methods))

    success, encoder_output = run_command([tool, "-hide_banner", "-encoders"])
    encoders = set()
    if success:
        for line in encoder_output.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                encoders.add(parts[1])

    gpu_encoders = sorted(name for name in encoders if any(marker in name for marker in ("_vaapi", "_vulkan", "_nvenc", "_amf", "_qsv")))
    print_status("FFmpeg GPU encoders", bool(gpu_encoders), ", ".join(gpu_encoders) if gpu_encoders else "none detected")

    success, decoder_output = run_command([tool, "-hide_banner", "-decoders"])
    decoders = set()
    if success:
        for line in decoder_output.splitlines():
            parts = line.split()
            if len(parts) >= 2:
                decoders.add(parts[1])

    gpu_decoders = sorted(name for name in decoders if any(marker in name for marker in ("_cuvid", "_v4l2m2m", "vulkan")))
    print_status("FFmpeg GPU decoders", bool(gpu_decoders), ", ".join(gpu_decoders) if gpu_decoders else "none detected")

    dri_device = "/dev/dri/renderD128"
    if "h264_vaapi" in gpu_encoders and os.path.exists(dri_device) and os.access(dri_device, os.R_OK | os.W_OK):
        encode_success, encode_output = run_command([
            tool, "-v", "error", "-vaapi_device", dri_device,
            "-f", "lavfi", "-i", "testsrc=size=64x64:rate=1",
            "-frames:v", "1", "-vf", "format=nv12,hwupload",
            "-c:v", "h264_vaapi", "-f", "null", "-",
        ])
        print_status("FFmpeg VA-API encode smoke test", encode_success, "h264_vaapi")

    if "vaapi" in methods:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as temporary_file:
            temporary_path = temporary_file.name

        create_success, _ = run_command([
            tool, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x64:rate=1",
            "-frames:v", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-y", temporary_path,
        ])
        if create_success:
            decode_success, decode_output = run_command([
                tool, "-v", "error", "-hwaccel", "vaapi",
                "-hwaccel_device", dri_device, "-i", temporary_path,
                "-frames:v", "1", "-f", "null", "-",
            ])
            print_status("FFmpeg VA-API decode smoke test", decode_success, "h264")
        os.unlink(temporary_path)


def check_tensorflow_gpu():
    try:
        import tensorflow as tf
    except ImportError:
        print_status("TensorFlow GPU", False, "tensorflow is not installed")
        return

    devices = tf.config.list_physical_devices("GPU")
    if not devices:
        print_status("TensorFlow GPU", False, "no GPU device detected")
        return

    try:
        with tf.device("/GPU:0"):
            left = tf.ones((1, 1))
            right = tf.ones((1, 1))
            tf.matmul(left, right)
        smoke_test = "small TensorFlow matrix operation passed"
    except Exception as error:
        print_status("TensorFlow GPU", False, f"GPU reported but smoke test failed: {error}")
        return

    print_status("TensorFlow GPU", True, f"{len(devices)} GPU device(s) detected; {smoke_test}")


def check_pytorch_gpu():
    try:
        import torch
    except ImportError:
        print_status("PyTorch GPU", False, "torch is not installed")
        return

    cuda_available = torch.cuda.is_available()
    if cuda_available:
        try:
            left = torch.ones((1, 1), device="cuda")
            right = torch.ones((1, 1), device="cuda")
            (left + right).cpu()
            smoke_test = "small CUDA tensor operation passed"
        except Exception as error:
            print_status("PyTorch GPU", False, f"CUDA reported but smoke test failed: {error}")
            return
        print_status("PyTorch GPU", True, f"{torch.cuda.device_count()} device(s); {smoke_test}")
        return

    print_status("PyTorch GPU", False, "CUDA/ROCm is not available")


def main():
    print("GPU capability probe")
    print("===================")
    check_dri_access()
    check_vulkan()
    check_opencl()
    check_vaapi()
    check_ffmpeg_acceleration()
    check_tensorflow_gpu()
    check_pytorch_gpu()


if __name__ == "__main__":
    main()
