import torch
from torch import nn
import torch.nn.functional as F
from torchvision.models import resnet18


class UNet(nn.Module):
    def __init__(self):
        super().__init__()
        encoder = resnet18(weights=None)
        self.stages = nn.ModuleList(
            [
                nn.Sequential(encoder.conv1, encoder.bn1, encoder.relu),
                nn.Sequential(encoder.maxpool, encoder.layer1),
                encoder.layer2,
                encoder.layer3,
                encoder.layer4,
            ]
        )
        self.up = nn.ModuleList(
            [
                nn.Sequential(
                    nn.Conv2d(a, b, 3, padding=1, bias=False),
                    nn.BatchNorm2d(b),
                    nn.ReLU(),
                    nn.Conv2d(b, b, 3, padding=1, bias=False),
                    nn.BatchNorm2d(b),
                    nn.ReLU(),
                )
                for a, b in [(768, 256), (384, 128), (192, 64), (128, 32)]
            ]
        )
        self.head = nn.Conv2d(32, 1, 1)

    def forward(self, x):
        size = x.shape[-2:]
        features = []
        for stage in self.stages:
            x = stage(x)
            features.append(x)
        for block, skip in zip(self.up, features[-2::-1], strict=True):
            x = block(
                torch.cat(
                    [
                        F.interpolate(
                            x, skip.shape[-2:], mode="bilinear", align_corners=False
                        ),
                        skip,
                    ],
                    1,
                )
            )
        return F.interpolate(self.head(x), size, mode="bilinear", align_corners=False)[
            :, 0
        ]


def loss(logits, y, valid):
    if not valid.any():
        raise ValueError("No valid pixels")
    a, b = logits[valid].float(), y[valid].float()
    p = a.sigmoid()
    return 0.5 * (
        F.binary_cross_entropy_with_logits(a, b)
        + 1
        - (2 * (p * b).sum() + 1) / (p.sum() + b.sum() + 1)
    )
