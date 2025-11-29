import random
import math
from typing import List, Optional, Tuple

class NeuralNetwork:
    def __init__(self, layers: List[int], weights: Optional[List[List[List[float]]]] = None,
                 biases: Optional[List[List[float]]] = None):
        self.layers = layers
        self.weights = weights if weights is not None else [
            [[random.gauss(0, 0.5) for _ in range(layers[i])] for _ in range(layers[i + 1])]
            for i in range(len(layers) - 1)
        ]
        self.biases = biases if biases is not None else [
            [random.gauss(0, 0.5) for _ in range(layers[i + 1])] for i in range(len(layers) - 1)
        ]

    @staticmethod
    def random(layers: List[int]) -> "NeuralNetwork":
        return NeuralNetwork(layers)

    def forward(self, inputs: List[float]) -> List[float]:
        a = inputs[:]
        for W, b in zip(self.weights, self.biases):
            next_a = []
            for row_w, bi in zip(W, b):
                z = sum(w * x for w, x in zip(row_w, a)) + bi
                # activation
                next_a.append(math.tanh(z))
            a = next_a
        return a

    def copy(self) -> "NeuralNetwork":
        weights_copy = [[[w for w in row] for row in layer] for layer in self.weights]
        biases_copy = [[b for b in layer] for layer in self.biases]
        return NeuralNetwork(self.layers[:], weights_copy, biases_copy)

    def mutate(self, mutation_rate: float = 0.1, mutation_std: float = 0.1) -> None:
        for li, layer in enumerate(self.weights):
            for i in range(len(layer)):
                for j in range(len(layer[i])):
                    if random.random() < mutation_rate:
                        layer[i][j] += random.gauss(0, mutation_std)
        for li, layer in enumerate(self.biases):
            for i in range(len(layer)):
                if random.random() < mutation_rate:
                    layer[i] += random.gauss(0, mutation_std)

    def serialize(self) -> Tuple[List[int], List[List[List[float]]], List[List[float]]]:
        return (self.layers, self.weights, self.biases)

    @staticmethod
    def deserialize(data: Tuple[List[int], List[List[List[float]]], List[List[float]]]) -> "NeuralNetwork":
        layers, weights, biases = data
        return NeuralNetwork(layers, weights, biases)
