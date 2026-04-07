"""Mô hình Deep Learning phân tích hành vi khách hàng."""

import torch
import torch.nn as nn

from behavior_analysis.dataset import INPUT_DIM, NUM_CLASSES


class BehaviorModel(nn.Module):
    """Mạng neural dự đoán hành vi tiếp theo của khách hàng."""

    def __init__(self, input_dim: int = INPUT_DIM, num_classes: int = NUM_CLASSES) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(32, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class BehaviorTrainer:
    """Huấn luyện và đánh giá BehaviorModel."""

    def __init__(self, model: BehaviorModel, lr: float = 0.001) -> None:
        self.model = model
        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = torch.optim.Adam(model.parameters(), lr=lr)

    def train(
        self,
        X: torch.Tensor,
        y: torch.Tensor,
        epochs: int = 50,
        batch_size: int = 64,
        validation_split: float = 0.2,
    ) -> dict:
        """Huấn luyện mô hình, trả về lịch sử loss/accuracy."""
        n = len(X)
        val_size = int(n * validation_split)
        indices = torch.randperm(n)
        val_idx, train_idx = indices[:val_size], indices[val_size:]

        X_train, y_train = X[train_idx], y[train_idx]
        X_val, y_val = X[val_idx], y[val_idx]

        history: dict[str, list[float]] = {
            "train_loss": [], "val_loss": [], "train_acc": [], "val_acc": [],
        }

        import time

        print(f"\n  Train: {len(X_train)} samples | Val: {len(X_val)} samples | Batch: {batch_size}")
        print(f"  {'Epoch':>7} {'Train Loss':>11} {'Train Acc':>10} {'Val Loss':>10} {'Val Acc':>9} {'Time':>7}")
        print(f"  {'─' * 58}")

        t_start = time.time()

        for epoch in range(epochs):
            t_epoch = time.time()
            self.model.train()
            perm = torch.randperm(len(X_train))
            X_train, y_train = X_train[perm], y_train[perm]

            total_loss = 0.0
            correct = 0
            total = 0

            for i in range(0, len(X_train), batch_size):
                xb = X_train[i:i + batch_size]
                yb = y_train[i:i + batch_size]

                logits = self.model(xb)
                loss = self.criterion(logits, yb)

                self.optimizer.zero_grad()
                loss.backward()
                self.optimizer.step()

                total_loss += loss.item() * len(xb)
                correct += (logits.argmax(1) == yb).sum().item()
                total += len(xb)

            train_loss = total_loss / total
            train_acc = correct / total
            history["train_loss"].append(train_loss)
            history["train_acc"].append(train_acc)

            # Validation
            val_metrics = self.evaluate(X_val, y_val)
            history["val_loss"].append(val_metrics["loss"])
            history["val_acc"].append(val_metrics["accuracy"])

            elapsed = time.time() - t_epoch
            print(f"  {epoch + 1:>3}/{epochs}   {train_loss:>10.4f}  {train_acc:>9.4f}  {val_metrics['loss']:>9.4f}  {val_metrics['accuracy']:>8.4f}  {elapsed:>5.2f}s")

        total_time = time.time() - t_start
        print(f"  {'─' * 58}")
        print(f"  Hoàn thành {epochs} epochs trong {total_time:.1f}s")

        return history

    def evaluate(self, X: torch.Tensor, y: torch.Tensor) -> dict:
        """Đánh giá mô hình trên tập dữ liệu."""
        self.model.eval()
        with torch.no_grad():
            logits = self.model(X)
            loss = self.criterion(logits, y).item()
            preds = logits.argmax(1)
            accuracy = (preds == y).float().mean().item()
        return {"loss": loss, "accuracy": accuracy, "predictions": preds}

    def predict(self, X: torch.Tensor) -> torch.Tensor:
        """Dự đoán class cho input."""
        self.model.eval()
        with torch.no_grad():
            return self.model(X).argmax(1)

    def save_model(self, path: str) -> None:
        torch.save(self.model.state_dict(), path)

    def load_model(self, path: str) -> None:
        self.model.load_state_dict(torch.load(path, weights_only=True))
