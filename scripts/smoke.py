import sys

sys.path.insert(0, "src")
from saxonfootprints.models import UNet, loss
import torch

print(torch.__version__, torch.cuda.get_device_name(), flush=True)
torch.manual_seed(42)
m = UNet().cuda()
x = torch.rand(2, 3, 512, 512, device="cuda")
with torch.autocast("cuda"):
    z = m(x)
    v = loss(z, x[:, 0] > 0.5, torch.ones_like(z, dtype=torch.bool))
v.backward()
assert torch.isfinite(v)
print(
    "Synthetic loss",
    v.item(),
    "peak allocated",
    torch.cuda.max_memory_allocated(),
    flush=True,
)
