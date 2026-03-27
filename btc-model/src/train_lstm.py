"""
PyTorch LSTM on sliding windows (default 24×75). Optuna tuning.
  python src/train_lstm.py [--trials N] [--quick]
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path
from typing import List, Tuple

import numpy as np
import optuna
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

_SRC = Path(__file__).resolve().parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from data_loader import load_train_val_test
from evaluate import compare_models, evaluate_model

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _build_sequences(X: np.ndarray, y: np.ndarray, window: int) -> Tuple[np.ndarray, np.ndarray]:
    n = len(X)
    xs: List[np.ndarray] = []
    ys: List[float] = []
    for i in range(window - 1, n):
        xs.append(X[i - window + 1 : i + 1])
        ys.append(y[i])
    return np.stack(xs, dtype=np.float32), np.array(ys, dtype=np.float32)


class LSTMRegressor(nn.Module):
    def __init__(
        self,
        n_features: int,
        hidden: int,
        num_layers: int,
        dropout: float,
    ) -> None:
        super().__init__()
        self.lstm = nn.LSTM(
            n_features,
            hidden,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        o, _ = self.lstm(x)
        last = o[:, -1, :]
        return self.head(self.dropout(last)).squeeze(-1)


def _loss(pred: torch.Tensor, target: torch.Tensor, dir_weight: float) -> torch.Tensor:
    mse = torch.mean((pred - target) ** 2)
    wrong_dir = torch.relu(-(pred * target))
    return mse + dir_weight * torch.mean(wrong_dir)


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    opt: torch.optim.Optimizer,
    sched,
    device: torch.device,
    dir_weight: float,
) -> float:
    model.train()
    tot = 0.0
    for xb, yb in loader:
        xb, yb = xb.to(device), yb.to(device)
        opt.zero_grad()
        pred = model(xb)
        loss = _loss(pred, yb, dir_weight)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        tot += loss.item() * len(xb)
    return tot / len(loader.dataset)


@torch.no_grad()
def eval_loss(model: nn.Module, loader: DataLoader, device: torch.device, dir_weight: float) -> float:
    model.eval()
    tot = 0.0
    for xb, yb in loader:
        xb, yb = xb.to(device), yb.to(device)
        pred = model(xb)
        tot += _loss(pred, yb, dir_weight).item() * len(xb)
    return tot / len(loader.dataset)


@torch.no_grad()
def predict_loader(model: nn.Module, loader: DataLoader, device: torch.device) -> np.ndarray:
    model.eval()
    out: List[np.ndarray] = []
    for xb, _ in loader:
        xb = xb.to(device)
        out.append(model(xb).cpu().numpy())
    return np.concatenate(out, axis=0)


def run_trial(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    trial: optuna.Trial,
    device: torch.device,
) -> float:
    window = trial.suggest_int("window", 12, 48)
    hidden = trial.suggest_categorical("hidden", [64, 96, 128, 192])
    num_layers = trial.suggest_int("num_layers", 1, 3)
    dropout = trial.suggest_float("dropout", 0.1, 0.45)
    lr = trial.suggest_float("lr", 1e-4, 3e-3, log=True)
    batch_size = trial.suggest_categorical("batch_size", [256, 512, 1024])
    dir_weight = trial.suggest_float("dir_weight", 0.05, 0.5)
    epochs = trial.suggest_int("epochs", 15, 45)

    Xtr, ytr = _build_sequences(X_train, y_train, window)
    Xva, yva = _build_sequences(X_val, y_val, window)
    if len(Xtr) < 500 or len(Xva) < 100:
        return 1e9

    tr_ds = TensorDataset(torch.from_numpy(Xtr), torch.from_numpy(ytr))
    va_ds = TensorDataset(torch.from_numpy(Xva), torch.from_numpy(yva))
    tr_ld = DataLoader(tr_ds, batch_size=batch_size, shuffle=True, drop_last=False)
    va_ld = DataLoader(va_ds, batch_size=batch_size, shuffle=False)

    model = LSTMRegressor(X_train.shape[1], hidden, num_layers, dropout).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    steps = epochs * max(1, len(tr_ld))
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=lr, total_steps=steps, pct_start=0.15
    )

    best = float("inf")
    for _ in range(epochs):
        train_one_epoch(model, tr_ld, opt, sched, device, dir_weight)
        v = eval_loss(model, va_ld, device, dir_weight)
        best = min(best, v)

    trial.set_user_attr("window", window)
    trial.set_user_attr("hidden", hidden)
    trial.set_user_attr("num_layers", num_layers)
    trial.set_user_attr("dropout", dropout)
    trial.set_user_attr("lr", lr)
    trial.set_user_attr("batch_size", batch_size)
    trial.set_user_attr("dir_weight", dir_weight)
    trial.set_user_attr("epochs", epochs)
    return best


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=50)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--csv", type=str, default=None)
    args = parser.parse_args()
    n_trials = 5 if args.quick else args.trials

    csv_path = Path(args.csv) if args.csv else None
    X_train_df, y_train, X_val_df, y_val, X_test_df, y_test, feature_cols = load_train_val_test(csv_path)

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train_df.values)
    X_val = scaler.transform(X_val_df.values)
    X_test = scaler.transform(X_test_df.values)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"LSTM device={device} | trials={n_trials}")

    study = optuna.create_study(direction="minimize")

    def obj(trial: optuna.Trial) -> float:
        return run_trial(X_train, y_train, X_val, y_val, trial, device)

    study.optimize(obj, n_trials=n_trials, show_progress_bar=True)

    ua = study.best_trial.user_attrs
    w = int(ua.get("window", 24))
    hidden = int(ua.get("hidden", 128))
    nl = int(ua.get("num_layers", study.best_params.get("num_layers", 2)))
    dr = float(ua.get("dropout", study.best_params.get("dropout", 0.2)))
    lr = float(ua.get("lr", study.best_params.get("lr", 1e-3)))
    bs = int(ua.get("batch_size", study.best_params.get("batch_size", 512)))
    dw = float(ua.get("dir_weight", study.best_params.get("dir_weight", 0.2)))
    ep = int(ua.get("epochs", study.best_params.get("epochs", 30)))

    Xtr_full = np.vstack([X_train, X_val])
    ytr_full = np.concatenate([y_train, y_val])
    Xtr_s, ytr_s = _build_sequences(Xtr_full, ytr_full, w)
    Xte_s, yte_s = _build_sequences(X_test, y_test, w)

    tr_ds = TensorDataset(torch.from_numpy(Xtr_s), torch.from_numpy(ytr_s))
    te_ds = TensorDataset(torch.from_numpy(Xte_s), torch.from_numpy(yte_s))
    tr_ld = DataLoader(tr_ds, batch_size=bs, shuffle=True)
    te_ld = DataLoader(te_ds, batch_size=bs, shuffle=False)

    model = LSTMRegressor(X_train.shape[1], hidden, nl, dr).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    steps = ep * max(1, len(tr_ld))
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps, pct_start=0.15)

    for _ in range(ep):
        train_one_epoch(model, tr_ld, opt, sched, device, dw)

    pred = predict_loader(model, te_ld, device)
    ev = evaluate_model("lstm_seq", pred, y_test[w - 1 :])

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), MODELS_DIR / "lstm.pt")
    with open(MODELS_DIR / "lstm_meta.pkl", "wb") as f:
        pickle.dump(
            {
                "scaler": scaler,
                "feature_cols": feature_cols,
                "window": w,
                "hidden": hidden,
                "num_layers": nl,
                "dropout": dr,
            },
            f,
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "lstm_study.json", "w") as f:
        json.dump({"best": study.best_params, "value": study.best_value}, f, indent=2)
    compare_models([ev], RESULTS_DIR / "lstm_eval.csv")
    print(ev)


if __name__ == "__main__":
    main()
