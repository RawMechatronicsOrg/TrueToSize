"""The two pictures: every tried way as a dot, and the part as it lies on the plate in each offered way."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from judge import lie
from mesh import facing, frame
from voxels import crossings

NAMES = {"strong": "strongest layers", "even": "in between", "few": "fewest supports"}
PART, HELD, PULLED, POST = np.array([[205, 208, 212], [46, 107, 178], [226, 110, 32], [236, 205, 120]]) / 255
VIEW, LIGHT = [1.0, -1.7, 1.5], [-0.15, -0.55, 0.82]    # where the part is looked at from, and where the light comes from
PIXELS = 700            # size of its picture before it is halved
BOX = np.array([[0, 2, 1], [1, 2, 3], [4, 5, 6], [5, 7, 6], [0, 1, 4], [1, 5, 4], [2, 6, 3], [3, 6, 7], [0, 4, 2], [2, 4, 6], [1, 3, 5], [3, 7, 5]])


def label(name, best):
    """An offered way in words; one that was asked for keeps its name."""
    return NAMES.get(name, name) + (" (suggested)" if name == best else "")


def chart(path, bench, ways, title):
    """Supports against strength of the layers: a dot for every direction that was tried, and the ways by name."""
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=110)
    for on, size, colour, text in ((~bench.stands, 9, "#d5d8dc", "would fall over"), (bench.stands, 13, "#7f93a8", "stands on the plate")):
        ax.scatter(bench.support[on], bench.strength[on], s=size, c=colour, lw=0, label=text)
    for name, way in ways.items():
        ax.scatter(way["support"], way["layers"], s=75, c=[PULLED], ec="white", zorder=4)
        ax.annotate(label(name, bench.best), (way["support"], way["layers"]), (9, 7 if name == "strong" else -14), textcoords="offset points",
                    weight="bold", zorder=3, bbox={"fc": "white", "ec": "none", "alpha": 0.8, "pad": 1})
    ax.set(xlabel="supports, cm³", ylabel="strength of the layers, %", ylim=(0, None))
    ax.set_title(title, loc="left", weight="bold")
    ax.set_xlim(-0.02 * bench.support.max(), None)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color="#eceef0")
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 0.99), ncols=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def look(t, colour, view=VIEW):
    """A shaded picture of triangles from far away: of all that a line of sight meets the nearest is seen."""
    turn = frame(view)
    side = np.cross([0, 0, 1], turn[:, 2])
    side /= np.linalg.norm(side)
    turn = np.stack([side, np.cross(turn[:, 2], side), turn[:, 2]], 1)
    q = t @ turn
    low, size = q.reshape(-1, 3).min(0), np.ptp(q.reshape(-1, 3), 0)
    q = (q - low) / size[:2].max() * PIXELS
    n = np.ceil(size[:2] / size[:2].max() * PIXELS).astype(int) // 2 * 2 + 2
    x, y, z, k = crossings(q, n)
    top = np.full(n, -np.inf)
    np.maximum.at(top, (x, y), z)
    seen = z == top[x, y]
    image = np.ones((*n, 3))
    image[x[seen], y[seen]] = (colour * (0.55 + 0.45 * (facing(t)[0] @ LIGHT).clip(-0.6, 1))[:, None]).clip(0, 1)[k[seen]]
    image = image.reshape(n[0] // 2, 2, n[1] // 2, 2, 3).mean((1, 3))                  # two pixels into one: smooth edges
    return image.transpose(1, 0, 2)[::-1]


def positions(path, bench, ways, held, pulled, title):
    """The part with its supports as it is printed in each of the ways, seen from the side. held, pulled: triangles."""
    fig, axes = plt.subplots(1, len(ways), figsize=(3.6 * len(ways), 3.9), dpi=110, squeeze=False)
    mesh, above = bench.mesh, 1e-4 * bench.mesh.diagonal
    faces = [t + above * facing(t)[0][:, None] for t in (held, pulled)]
    images = []
    for name, way in ways.items():
        _, posts, step = lie(mesh, way["up"], 1.5 * bench.h, posts=True)
        x, y, low, high = posts.T
        corner = np.stack([np.stack([x + i * step[0] / 2, y + j * step[1] / 2, z], 1) for i in (-1, 1) for j in (-1, 1) for z in (low, high)], 1)
        corner[..., 2] += (mesh.t @ way["up"]).min()
        things = [*(t @ frame(way["up"]) for t in (mesh.t, *faces)), corner[:, BOX].reshape(-1, 3, 3)]
        images.append(look(np.concatenate(things), np.repeat([PART, HELD, PULLED, POST], [len(t) for t in things], 0)))
    high, wide = np.max([image.shape[:2] for image in images], 0) / 2
    for ax, image, (name, way) in zip(axes[0], images, ways.items()):
        ax.imshow(image)
        ax.set(xlim=np.add(image.shape[1] / 2, (-wide, wide)), ylim=np.add(image.shape[0] / 2, (high, -high)))
        ax.set_title(f"{label(name, bench.best)}\nlayers {way['layers']:.0f} %, supports {way['support']:.1f} cm³", fontsize=10)
        ax.axis("off")
    fig.suptitle(title, fontsize=11, weight="bold")
    fig.legend(handles=[Line2D([], [], marker="s", ls="", ms=8, c=c, label=l) for c, l in ((HELD, "held"), (PULLED, "loaded"), (POST, "supports"))],
               loc="lower center", ncols=3, frameon=False)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(path)
    plt.close(fig)
