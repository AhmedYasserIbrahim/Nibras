"""EEGNet (Lawhern et al., 2018) and EEG-TCNet (Ingolfsson et al., 2020)
wrapped as scikit-learn compatible classifiers. Requires TensorFlow."""

from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.preprocessing import LabelEncoder
from sklearn.utils.class_weight import compute_class_weight

from .config import RANDOM_STATE


def eegnet(n_classes, n_channels, n_samples, dropout=0.6, kern_length=64,
           F1=8, D=2, norm_rate=0.25, l2_reg=1e-4):
    from tensorflow.keras import layers, models, regularizers
    from tensorflow.keras.constraints import max_norm

    reg = regularizers.l2(l2_reg)
    inp = layers.Input(shape=(n_channels, n_samples, 1))
    x = layers.Conv2D(F1, (1, kern_length), padding="same", use_bias=False,
                      kernel_regularizer=reg)(inp)
    x = layers.BatchNormalization()(x)
    x = layers.DepthwiseConv2D((n_channels, 1), use_bias=False, depth_multiplier=D,
                               depthwise_constraint=max_norm(1.0),
                               depthwise_regularizer=reg)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("elu")(x)
    x = layers.AveragePooling2D((1, 4))(x)
    x = layers.Dropout(dropout)(x)
    x = layers.SeparableConv2D(F1 * D, (1, 16), padding="same", use_bias=False,
                               depthwise_regularizer=reg,
                               pointwise_regularizer=reg)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("elu")(x)
    x = layers.AveragePooling2D((1, 8))(x)
    x = layers.Dropout(dropout)(x)
    x = layers.Flatten()(x)
    x = layers.Dense(n_classes, kernel_constraint=max_norm(norm_rate),
                     kernel_regularizer=reg)(x)
    return models.Model(inp, layers.Activation("softmax")(x))


def eeg_tcnet(n_classes, n_channels, n_samples, n_blocks=2, F1=8, D=2,
              kernel_s=4, kernel_t=32, dropout=0.5, dropout_eeg=0.3, l2_reg=1e-4):
    from tensorflow.keras import layers, models, regularizers
    from tensorflow.keras.constraints import max_norm

    reg = regularizers.l2(l2_reg)
    F2 = F1 * D
    inp = layers.Input(shape=(n_channels, n_samples, 1))
    x = layers.Conv2D(F1, (1, kernel_t), padding="same", use_bias=False,
                      kernel_regularizer=reg)(inp)
    x = layers.BatchNormalization()(x)
    x = layers.DepthwiseConv2D((n_channels, 1), depth_multiplier=D, use_bias=False,
                               depthwise_constraint=max_norm(1.0),
                               depthwise_regularizer=reg)(x)
    x = layers.BatchNormalization()(x)
    x = layers.Activation("elu")(x)
    x = layers.AveragePooling2D((1, 4))(x)
    x = layers.Dropout(dropout_eeg)(x)

    for _ in range(n_blocks):
        residual = x
        for i in range(2):
            x = layers.SeparableConv2D(F2, (1, kernel_s), padding="same",
                                       use_bias=False, depthwise_regularizer=reg,
                                       pointwise_regularizer=reg)(x)
            x = layers.BatchNormalization()(x)
            if i == 0:
                x = layers.Activation("elu")(x)
        x = layers.Activation("elu")(layers.Add()([x, residual]))
        x = layers.AveragePooling2D((1, 2))(x)
        x = layers.Dropout(dropout)(x)

    x = layers.Flatten()(x)
    x = layers.Dense(n_classes, kernel_constraint=max_norm(0.25))(x)
    return models.Model(inp, layers.Activation("softmax")(x))


ARCHITECTURES = {"eegnet": eegnet, "eeg_tcnet": eeg_tcnet}


class KerasEEGClassifier(BaseEstimator, ClassifierMixin):
    """Trains with Adam, class-balanced weights, a 10% validation split taken
    from the training data, and early stopping on validation loss."""

    def __init__(self, architecture="eegnet", epochs=150, batch_size=32,
                 learning_rate=1e-3, patience=20, verbose=0):
        self.architecture = architecture
        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.patience = patience
        self.verbose = verbose

    def fit(self, X, y):
        import tensorflow as tf

        tf.random.set_seed(RANDOM_STATE)
        self.encoder_ = LabelEncoder().fit(y)
        y_enc = self.encoder_.transform(y)
        self.classes_ = self.encoder_.classes_
        n_classes = len(self.classes_)

        weights = compute_class_weight("balanced", classes=np.arange(n_classes), y=y_enc)
        X = np.asarray(X, dtype=np.float32)[..., None]
        self.model_ = ARCHITECTURES[self.architecture](n_classes, X.shape[1], X.shape[2])
        self.model_.compile(optimizer=tf.keras.optimizers.Adam(self.learning_rate),
                            loss="sparse_categorical_crossentropy")
        self.model_.fit(
            X, y_enc, validation_split=0.1, epochs=self.epochs,
            batch_size=self.batch_size, class_weight=dict(enumerate(weights)),
            callbacks=[tf.keras.callbacks.EarlyStopping(
                monitor="val_loss", patience=self.patience, restore_best_weights=True)],
            verbose=self.verbose,
        )
        return self

    def predict(self, X):
        X = np.asarray(X, dtype=np.float32)[..., None]
        probs = self.model_.predict(X, verbose=0)
        return self.encoder_.inverse_transform(probs.argmax(axis=1))
