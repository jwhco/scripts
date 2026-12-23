# Available GPU Acceleration

## Deployment

To test all GPU aspects, you'll need supporting applications.

```bash
sudo apt-get update
sudo apt-get install -y   vulkan-tools mesa-vulkan-drivers   clinfo ocl-icd-libopencl1 mesa-opencl-icd   vainfo libva-drm2 libva2   mesa-va-drivers   ffmpeg
```

For intel hardwhere, add:

```bash
sudo apt-get install -y intel-media-va-driver
```

Once installed, `git clone https://github.com/jwhco/scripts.git` to run tests.

Then in Python environment:

```bash
pip install tensorflow torch
```

Before running scirpt.

