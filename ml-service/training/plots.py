"""Charts for the report, slides and paper. Called at the end of train.py."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from app.features import FEATURES, LABELS

BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "text.color": INK,
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": INK,
                     "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True})


def save(fig, folder, name):
    fig.tight_layout()
    fig.savefig(folder / name, dpi=200, facecolor="white")
    plt.close(fig)


def bars(ax, labels, values, title, fmt):
    pos = np.arange(len(labels))[::-1]
    ax.barh(pos, values, height=0.5, color=BLUE)
    for p, v in zip(pos, values):
        ax.text(v, p, " " + fmt.format(v), va="center", color=INK, fontsize=9)
    ax.set_yticks(pos, labels, color=INK)
    ax.set_xlim(0, max(values) * 1.18)
    ax.set_title(title)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])


def draw_all(df, summary, folder):
    data = np.load(folder / "plot_data.npz")
    models = summary["models"]
    names = [m["name"] for m in models]

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, key, title in zip(axes, ("mae", "rmse", "r2"),
                              ("MAE (lower is better)", "RMSE (lower is better)", "R² (higher is better)")):
        bars(ax, names, [m["test"][key] for m in models], title, "{:.3f}")
    save(fig, folder, "model_comparison.png")

    fig, ax = plt.subplots(figsize=(7, 3.6))
    imp = summary["importance"]
    bars(ax, [i["label"] for i in imp], [100 * i["mean_abs_shap"] for i in imp],
         "Average effect on the estimate (percentage points)", "{:.1f}")
    save(fig, folder, "shap_importance.png")

    fig, ax = plt.subplots(figsize=(7.5, 4))
    ramp = LinearSegmentedColormap.from_list("value", ["#9dc8f7", "#0e3d7e"])
    rng = np.random.default_rng(0)
    order = [FEATURES.index(i["feature"]) for i in imp]
    for row, j in enumerate(order):
        values = data["x_test"][:, j]
        shade = (values - values.min()) / (np.ptp(values) or 1)
        ax.scatter(100 * data["shap"][:, j], len(order) - 1 - row + rng.uniform(-0.18, 0.18, len(values)),
                   c=shade, cmap=ramp, s=18, linewidths=0)
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_yticks(range(len(order))[::-1], [LABELS[FEATURES[j]] for j in order], color=INK)
    ax.set_xlabel("Effect on the estimate (percentage points)")
    ax.set_title("SHAP values of the test students")
    bar = fig.colorbar(plt.cm.ScalarMappable(cmap=ramp), ax=ax, ticks=[0, 1], shrink=0.6)
    bar.ax.set_yticklabels(["Low value", "High value"])
    bar.outline.set_visible(False)
    save(fig, folder, "shap_summary.png")

    fig, ax = plt.subplots(figsize=(4.8, 4.6))
    ax.plot([0.3, 1], [0.3, 1], color=MUTED, lw=1.5, ls=(0, (6, 4)))
    ax.scatter(data["y_test"], data["pred"], s=30, color=BLUE, edgecolors="white", linewidths=0.8)
    ax.set(xlabel="Actual chance", ylabel="Predicted chance", xlim=(0.3, 1), ylim=(0.3, 1))
    ax.set_title(f"Test students, {summary['selected']['name']}")
    ax.grid(color=GRID, lw=0.8)
    save(fig, folder, "actual_vs_predicted.png")

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(data["loss"], color=BLUE, lw=2, label="Training")
    ax.plot(data["val_loss"], color=ORANGE, lw=2, label="Validation")
    ax.set_yscale("log")
    ax.set(xlabel="Epoch", ylabel="Loss (log scale)")
    ax.set_title("ANN training")
    ax.grid(color=GRID, lw=0.8)
    ax.legend(frameon=False)
    save(fig, folder, "ann_training.png")

    columns = FEATURES + ["chance"]
    corr = df[columns].corr().to_numpy()
    labels = [LABELS[f] for f in FEATURES] + ["Chance of admit"]
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(corr, cmap=LinearSegmentedColormap.from_list("corr", ["#cce3fd", "#0e3d7e"]), vmin=0.3, vmax=1)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{corr[i, j]:.2f}", ha="center", va="center", fontsize=9,
                    color="white" if corr[i, j] > 0.65 else INK)
    ax.set_xticks(range(len(labels)), labels, rotation=35, ha="right", color=INK)
    ax.set_yticks(range(len(labels)), labels, color=INK)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Correlation between the columns")
    save(fig, folder, "correlation.png")

    fig, axes = plt.subplots(2, 4, figsize=(12, 5))
    for ax, col, label in zip(axes.flat, columns, labels):
        ax.hist(df[col], bins=min(15, df[col].nunique()), color=BLUE, rwidth=0.9)
        ax.set_title(label, fontsize=10)
        ax.grid(axis="y", color=GRID, lw=0.8)
    save(fig, folder, "distributions.png")
