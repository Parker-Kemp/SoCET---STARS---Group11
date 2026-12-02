"""
mlp_train.py

Trains a small MLP on the scikit-learn digits dataset (8x8 images, digits 0-9)
and saves the weights so mlp_infer.py can run it on the FPGA.

Network: 64 inputs -> HIDDEN neurons (ReLU) -> 10 outputs
    every layer is one matrix multiply, which is exactly what the accelerator does

Run from the repo's top folder (VS Code terminal):
    pip install torch scikit-learn
    python python/mlp_train.py
"""

import numpy as np
import torch
import torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

HIDDEN = 64 #hidden layer size, 32 = 4 tiles (64 = 8 tiles also fits nicely)
EPOCHS = 600 #training passes over the whole training set
LEARNING_RATE = 0.01
SEED = 0 #fixed so every run trains the same model
WEIGHTS_FILE = "python/mlp_weights.npz"


def load_data():
    """Digits as integer pixels (0 to 16), split 80% train / 20% test.
    mlp_infer.py calls this too, so both scripts use the exact same split."""
    digits = load_digits()
    pixels = digits.data.astype(np.int64) #shape (1797, 64), each value 0..16
    labels = digits.target #the digit 0..9 for each image
    x_train, x_test, y_train, y_test = train_test_split(
        pixels, labels, test_size=0.2, random_state=SEED, stratify=labels)
    return x_train, x_test, y_train, y_test


def main():
    torch.manual_seed(SEED)
    x_train, x_test, y_train, y_test = load_data()

    #PyTorch wants float tensors. Divide by 16 so pixels are 0.0 to 1.0
    x_train_t = torch.tensor(x_train / 16.0, dtype=torch.float32)
    x_test_t = torch.tensor(x_test / 16.0, dtype=torch.float32)
    y_train_t = torch.tensor(y_train, dtype=torch.long)
    y_test_t = torch.tensor(y_test, dtype=torch.long)

    model = nn.Sequential(
        nn.Linear(64, HIDDEN), #layer 1: 64 pixels -> HIDDEN
        nn.ReLU(),
        nn.Linear(HIDDEN, 10), #layer 2: HIDDEN -> 10 digit scores
    )
    loss_fn = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)

    #Training loop: whole training set at once (it's tiny)
    for epoch in range(EPOCHS):
        scores = model(x_train_t)
        loss = loss_fn(scores, y_train_t)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if epoch % 50 == 0:
            print(f"epoch {epoch:3d}  loss {loss.item():.4f}")

    #Accuracy = fraction of images where the highest score is the right digit
    with torch.no_grad():
        train_acc = (model(x_train_t).argmax(dim=1) == y_train_t).float().mean().item()
        test_acc = (model(x_test_t).argmax(dim=1) == y_test_t).float().mean().item()
    print(f"float accuracy: train {train_acc * 100:.1f}%, test {test_acc * 100:.1f}%")

    #Save weights as plain NumPy arrays.
    #PyTorch stores Linear weights as (out, in); transpose to (in, out) so that
    #layer output = input @ W, which matches the FPGA's A @ B (A = images, B = weights)
    layer1 = model[0]
    layer2 = model[2]
    np.savez(WEIGHTS_FILE,
             W1=layer1.weight.detach().numpy().T, #(64, HIDDEN)
             b1=layer1.bias.detach().numpy(),      #(HIDDEN,)
             W2=layer2.weight.detach().numpy().T, #(HIDDEN, 10)
             b2=layer2.bias.detach().numpy())      #(10,)
    print(f"saved weights to {WEIGHTS_FILE}")


if __name__ == "__main__":
    main()
